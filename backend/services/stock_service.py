import requests
from pathlib import Path
from urllib.parse import urljoin, urlparse
from typing import Any
from datetime import datetime
import re
import time
from bs4 import BeautifulSoup
import urllib3

# Disable insecure request warnings for ssl verify=False fallback
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

try:
    import yfinance as yf
except ImportError:
    yf = None

def log(step: str, data=None):
    print(f"\n🔹 [ANNUAL REPORT] {step}")
    if data is not None:
        print(data)

def is_annual_report(candidate):
    """Filter to identify actual annual reports vs newsletters/other documents."""
    text = (candidate.get("title", "") + candidate.get("url", "")).lower()
    text_clean = text.replace("-", " ").replace("_", " ")
    
    return (
        "annual report" in text_clean or
        "integrated report" in text_clean or
        "annualreport" in text or
        "financial report" in text_clean
    )

# Configuration constants - should be imported from config
BASE_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7",
    "Accept-Language": "en-US,en;q=0.9",
    "Accept-Encoding": "gzip, deflate, br",
    "Connection": "keep-alive",
    "Upgrade-Insecure-Requests": "1",
    "Sec-Ch-Ua": '"Not_A Brand";v="8", "Chromium";v="120", "Google Chrome";v="120"',
    "Sec-Ch-Ua-Mobile": "?0",
    "Sec-Ch-Ua-Platform": '"Windows"',
    "Sec-Fetch-Dest": "document",
    "Sec-Fetch-Mode": "navigate",
    "Sec-Fetch-Site": "none",
    "Sec-Fetch-User": "?1",
}

DOWNLOADS_DIR = Path("downloads/annual_reports")
SEARCH_PAGE_KEYWORDS = (
    "investor",
    "annual",
    "report",
    "financial",
    "shareholder",
    "resource-center",
)
REPORT_KEYWORDS = (
    "annual report",
    "integrated annual report",
    "annualreport",
)
DIRECT_REPORT_FILE_HINTS = (
    ".pdf",
    "integrated annual report",
    "annual report",
    "iar",
)

# Rate limiting & retry configuration
MAX_RETRIES = 3
INITIAL_BACKOFF = 2  # seconds
MAX_BACKOFF = 32  # seconds
REQUEST_DELAY = 1.0  # seconds between requests


class NSEStockFetcher:
    def __init__(self) -> None:
        self.session = requests.Session()
        self.session.headers.update(BASE_HEADERS)
        self.last_request_time = 0

    def _apply_rate_limit(self) -> None:
        """Enforce minimum delay between requests."""
        current_time = time.time()
        time_since_last_request = current_time - self.last_request_time
        if time_since_last_request < REQUEST_DELAY:
            time.sleep(REQUEST_DELAY - time_since_last_request)
        self.last_request_time = time.time()

    def _make_request_with_retry(
        self, method: str, url: str, **kwargs
    ) -> requests.Response:
        """Make HTTP request with exponential backoff retry logic."""
        backoff = INITIAL_BACKOFF
        last_exception = None

        if "verify" not in kwargs:
            kwargs["verify"] = False

        for attempt in range(MAX_RETRIES):
            try:
                self._apply_rate_limit()
                response = self.session.request(method, url, **kwargs)
                
                # Handle rate limiting
                if response.status_code == 429:
                    if attempt < MAX_RETRIES - 1:
                        wait_time = min(backoff, MAX_BACKOFF)
                        print(f"Rate limited. Waiting {wait_time}s before retry...")
                        time.sleep(wait_time)
                        backoff *= 2
                        continue
                
                response.raise_for_status()
                return response
            except requests.exceptions.RequestException as e:
                last_exception = e
                if attempt < MAX_RETRIES - 1:
                    wait_time = min(backoff, MAX_BACKOFF)
                    print(f"Request failed: {e}. Retrying in {wait_time}s...")
                    time.sleep(wait_time)
                    backoff *= 2

        if last_exception:
            raise last_exception
        raise RuntimeError("Request failed after all retries")

    def search_company(
        self, company_name: str, preferred_exchange: str | None = None
    ) -> list[dict[str, Any]]:
        normalized_matches: dict[str, dict[str, Any]] = {}
        explicit_match = self.match_explicit_ticker(company_name)
        if explicit_match:
            normalized_matches[explicit_match["ticker"]] = explicit_match

        for item in self.search_nse_company(company_name):
            normalized_matches[item["ticker"]] = item

        for item in self.search_yahoo_company(company_name):
            normalized_matches.setdefault(item["ticker"], item)

        matches = list(normalized_matches.values())
        if preferred_exchange in {"NSE", "BSE"}:
            filtered = [item for item in matches if item.get("exchange") == preferred_exchange]
            if filtered:
                return filtered
        return matches

    def match_explicit_ticker(self, company_name: str) -> dict[str, Any] | None:
        query = company_name.strip().upper()
        if not query.endswith((".NS", ".BO")):
            return None

        exchange = "NSE" if query.endswith(".NS") else "BSE"
        symbol = query.rsplit(".", 1)[0]
        info: dict[str, Any] = {}

        if yf is not None:
            try:
                self._apply_rate_limit()
                time.sleep(0.3)
                ticker_obj = yf.Ticker(query)
                info = ticker_obj.info
            except Exception as e:
                print(f"Warning: Could not fetch info for direct ticker {query}: {e}")
                info = {}

        return {
            "symbol": symbol,
            "ticker": query,
            "symbol_info": info.get("longName") or info.get("shortName") or symbol,
            "exchange": exchange,
            "exchange_code": "NS" if exchange == "NSE" else "BO",
            "activeSeries": ["EQ"] if exchange == "NSE" else [],
            "source": "direct_ticker",
        }

    @staticmethod
    def safe_yahoo_info(ticker_obj: Any) -> dict[str, Any]:
        try:
            return ticker_obj.info
        except Exception:
            return {}

    @staticmethod
    def safe_yahoo_fast_info(ticker_obj: Any) -> dict[str, Any]:
        try:
            return dict(ticker_obj.fast_info)
        except Exception:
            return {}

    @staticmethod
    def safe_yahoo_attr(ticker_obj: Any, attr_name: str, fallback: Any) -> Any:
        try:
            return getattr(ticker_obj, attr_name)
        except Exception:
            return fallback

    def search_nse_company(self, company_name: str) -> list[dict[str, Any]]:

        clean_query = (
            company_name.strip()
            .upper()
            .replace(".NS", "")
            .replace(".BO", "")
        )

        # Remove invalid characters
        clean_query = re.sub(r"[^A-Z0-9& ]", "", clean_query)

        # Prevent invalid NSE calls
        if not clean_query or len(clean_query) < 2:
            return []

        try:
            response = self._make_request_with_retry(
                "GET",
                "https://www.nseindia.com/api/search/autocomplete",
                params={"q": clean_query},
                timeout=20,
            )

            payload = response.json()

        except Exception as e:
            print(f"NSE search failed: {e}")
            return []

        results = payload.get("symbols", [])

        return [
            {
                "symbol": item["symbol"],
                "ticker": f"{item['symbol']}.NS",
                "symbol_info": item.get("symbol_info"),
                "exchange": "NSE",
                "exchange_code": "NS",
                "activeSeries": item.get("activeSeries", []),
                "source": "nse_search",
            }
            for item in results
            if item.get("result_type") == "symbol"
            and item.get("result_sub_type") == "equity"
            and item.get("symbol")
        ]

    def search_yahoo_company(self, company_name: str) -> list[dict[str, Any]]:
        response = self._make_request_with_retry(
            "GET",
            "https://query2.finance.yahoo.com/v1/finance/search",
            params={
                "q": company_name.strip(),
                "quotesCount": 10,
                "newsCount": 0,
                "enableFuzzyQuery": "true",
            },
            headers={"User-Agent": BASE_HEADERS["User-Agent"], "Accept": "application/json"},
            timeout=20,
        )

        quotes = response.json().get("quotes", [])
        results = []
        for item in quotes:
            symbol = item.get("symbol")
            exchange = item.get("exchange")
            if not symbol or item.get("quoteType") != "EQUITY":
                continue
            if exchange not in {"NSI", "BSE"}:
                continue

            exchange_code = "NS" if symbol.endswith(".NS") else "BO"
            results.append(
                {
                    "symbol": symbol.rsplit(".", 1)[0],
                    "ticker": symbol,
                    "symbol_info": item.get("longname") or item.get("shortname"),
                    "exchange": "NSE" if exchange == "NSI" else "BSE",
                    "exchange_code": exchange_code,
                    "activeSeries": ["EQ"] if exchange_code == "NS" else [],
                    "source": "yahoo_search",
                }
            )
        return results

    def pick_best_match(
        self,
        company_name: str,
        matches: list[dict[str, Any]],
        preferred_exchange: str | None = None,
    ) -> dict[str, Any]:
        query = company_name.strip().lower()
        prefers_bse = preferred_exchange == "BSE" or ".bo" in query or " bse" in query
        prefers_nse = preferred_exchange == "NSE" or ".ns" in query or " nse" in query

        def score(item: dict[str, Any]) -> tuple[int, int, int, int, int, int]:
            symbol = item.get("symbol", "").lower()
            ticker = item.get("ticker", "").lower()
            info = item.get("symbol_info", "").lower()
            active_series = item.get("activeSeries", [])
            exchange = item.get("exchange", "")

            exact_ticker = int(ticker == query or symbol == query)
            exact_name = int(info == query)
            query_in_name = int(query in info)
            regular_equity = int("EQ" in active_series)
            avoids_special_series = int(
                all(token not in symbol for token in ("pp", "re", "be", "bl"))
            )
            preferred_exchange = int(
                (prefers_bse and exchange == "BSE")
                or (prefers_nse and exchange == "NSE")
                or (not prefers_bse and not prefers_nse and exchange == "NSE")
            )

            return (
                preferred_exchange,
                exact_ticker,
                exact_name,
                query_in_name,
                regular_equity,
                avoids_special_series,
            )

        return max(matches, key=score)

    def get_quote(self, symbol: str) -> dict[str, Any]:
        headers = {"Referer": f"https://www.nseindia.com/get-quotes/equity?symbol={symbol}"}
        response = self._make_request_with_retry(
            "GET",
            "https://www.nseindia.com/api/quote-equity",
            params={"symbol": symbol},
            headers=headers,
            timeout=20,
        )
        return response.json()

    def get_trade_info(self, symbol: str) -> dict[str, Any]:
        headers = {"Referer": f"https://www.nseindia.com/get-quotes/equity?symbol={symbol}"}
        response = self._make_request_with_retry(
            "GET",
            "https://www.nseindia.com/api/quote-equity",
            params={"symbol": symbol, "section": "trade_info"},
            headers=headers,
            timeout=20,
        )
        return response.json()

    def get_extended_fundamentals(self, ticker: str, include_statements: bool = False) -> dict[str, Any]:
        # =========================
        # CACHE (VERY IMPORTANT)
        # =========================
        if not hasattr(self, "_yf_cache"):
            self._yf_cache = {}

        cache_key = f"{ticker}_{include_statements}"

        if cache_key in self._yf_cache:
            return self._yf_cache[cache_key]

        # =========================
        # YFINANCE NOT AVAILABLE
        # =========================
        if yf is None:
            return {
                "available": False,
                "message": "yfinance not installed",
            }

        try:
            # =========================
            # RATE LIMITING
            # =========================
            if hasattr(self, "_apply_rate_limit"):
                self._apply_rate_limit()

            import time
            time.sleep(0.8)

            print(f"[YF] Fetching fundamentals for {ticker}")

            ticker_obj = yf.Ticker(ticker)

            info = self.safe_yahoo_info(ticker_obj)
            fast_info = self.safe_yahoo_fast_info(ticker_obj)

            # =========================
            # EMPTY RESPONSE DETECTION
            # =========================
            if not info or not fast_info:
                print(f"[YF BLOCKED] Falling back to NSE for {ticker}")

                try:
                    symbol = ticker.replace(".NS", "")

                    nse_quote = self.get_quote(symbol)
                    trade_info = self.get_trade_info(symbol)

                    fallback_result = {
                        "available": True,
                        "source": "nse_fallback",

                        "price": nse_quote.get("priceInfo", {}).get("lastPrice"),
                        "market_cap": trade_info.get("marketDeptOrderBook", {})
                                            .get("tradeInfo", {})
                                            .get("totalMarketCap"),

                        "year_high": nse_quote.get("priceInfo", {}).get("yearHigh"),
                        "year_low": nse_quote.get("priceInfo", {}).get("yearLow"),

                        "message": "Yahoo blocked, using NSE data"
                    }

                    self._yf_cache[cache_key] = fallback_result
                    return fallback_result

                except Exception as e:
                    result = {
                        "available": False,
                        "message": "Yahoo blocked and NSE fallback failed",
                        "error": str(e),
                    }
                    self._yf_cache[cache_key] = result
                    return result

        except requests.exceptions.HTTPError as e:
            if e.response is not None and e.response.status_code == 429:
                result = {
                    "available": False,
                    "message": "Rate limited by Yahoo Finance. Try later.",
                    "error": "429_rate_limit",
                }
                self._yf_cache[cache_key] = result
                return result
            raise

        except Exception as e:
            print(f"[YF ERROR] {ticker}: {e}")
            result = {
                "available": False,
                "message": f"Unable to fetch fundamentals: {str(e)}",
                "error": str(type(e).__name__),
            }
            self._yf_cache[cache_key] = result
            return result

        # =========================
        # SAFE DATA EXTRACTION
        # =========================
        result = {
            "available": True,
            "website": info.get("website"),
            "exchange": fast_info.get("exchange"),
            "currency": fast_info.get("currency"),
            "shares_outstanding": fast_info.get("shares"),
            "market_cap_yf": fast_info.get("marketCap"),
            "fifty_day_avg": fast_info.get("fiftyDayAverage"),
            "two_hundred_day_avg": fast_info.get("twoHundredDayAverage"),
            "year_change": fast_info.get("yearChange"),
            "book_value": info.get("bookValue"),
            "price_to_book": info.get("priceToBook"),
            "trailing_eps": info.get("trailingEps"),
            "forward_eps": info.get("forwardEps"),
            "debt_to_equity": info.get("debtToEquity"),
            "revenue_growth": info.get("revenueGrowth"),
            "earnings_growth": info.get("earningsGrowth"),
            "gross_margin": info.get("grossMargins"),
            "operating_margin": info.get("operatingMargins"),
            "profit_margin": info.get("profitMargins"),
            "ebitda": info.get("ebitda"),
            "enterprise_value": info.get("enterpriseValue"),
            "ev_to_ebitda": info.get("enterpriseToEbitda"),
            "ev_to_revenue": info.get("enterpriseToRevenue"),
            "net_income": info.get("netIncomeToCommon"),
            "total_revenue": info.get("totalRevenue"),
            "dividend_rate": info.get("dividendRate"),
            "dividend_yield": info.get("dividendYield"),
            "payout_ratio": info.get("payoutRatio"),

            "ownership": self.extract_major_holders(
                self.safe_yahoo_attr(ticker_obj, "major_holders", None)
            ),

            "recent_dividends": self.extract_recent_dividends(
                self.safe_yahoo_attr(ticker_obj, "dividends", None)
            ),
        }

        # =========================
        # OPTIONAL HEAVY DATA (CONTROLLED)
        # =========================
        if include_statements:

            result["quarterly_summary"] = self.extract_statement_summary(
                self.safe_yahoo_attr(ticker_obj, "quarterly_financials", None),
                {
                    "Revenue": ["Total Revenue", "Operating Revenue", "Revenue"],
                    "Net Income": [
                        "Net Income",
                        "Net Income Common Stockholders",
                        "Net Income From Continuing Operation Net Minority Interest",
                    ],
                    "EBITDA": ["EBITDA", "Normalized EBITDA"],
                },
                periods=4,
            )

            result["annual_income_summary"] = self.extract_statement_summary(
                self.safe_yahoo_attr(ticker_obj, "financials", None),
                {
                    "Revenue": ["Total Revenue", "Operating Revenue", "Revenue"],
                    "Net Income": [
                        "Net Income",
                        "Net Income Common Stockholders",
                        "Net Income From Continuing Operation Net Minority Interest",
                    ],
                    "EBITDA": ["EBITDA", "Normalized EBITDA"],
                },
                periods=4,
            )

            result["balance_sheet_summary"] = self.extract_statement_summary(
                self.safe_yahoo_attr(ticker_obj, "balance_sheet", None),
                {
                    "Total Assets": ["Total Assets"],
                    "Total Debt": [
                        "Total Debt",
                        "Current Debt And Capital Lease Obligation"
                    ],
                    "Stockholders Equity": [
                        "Stockholders Equity",
                        "Total Equity Gross Minority Interest"
                    ],
                    "Cash & Short Term Investments": [
                        "Cash Cash Equivalents And Short Term Investments",
                        "Cash And Cash Equivalents",
                    ],
                },
                periods=4,
            )

            result["cashflow_summary"] = self.extract_statement_summary(
                self.safe_yahoo_attr(ticker_obj, "cashflow", None),
                {
                    "Operating Cash Flow": ["Operating Cash Flow"],
                    "Free Cash Flow": ["Free Cash Flow"],
                    "Capital Expenditure": ["Capital Expenditure"],
                    "Investing Cash Flow": ["Investing Cash Flow"],
                    "Financing Cash Flow": ["Financing Cash Flow"],
                },
                periods=4,
            )

        # =========================
        # CACHE STORE
        # =========================
        self._yf_cache[cache_key] = result

        return result

    def get_recent_annual_report(
        self,
        company_name: str,
        download: bool = True,
        preferred_exchange: str | None = None,
    ) -> dict[str, Any]:

        log("INPUT COMPANY", company_name)

        matches = self.search_company(company_name, preferred_exchange)
        log("MATCHES FOUND", matches)

        if not matches:
            log("ERROR", "No company found")
            raise ValueError(f"No Indian listed company found for '{company_name}'.")

        best_match = self.pick_best_match(
            company_name,
            matches,
            preferred_exchange=preferred_exchange,
        )

        log("BEST MATCH", best_match)

        symbol = best_match["symbol"]
        ticker = best_match["ticker"]
        company = best_match.get("symbol_info") or company_name

        website = self.get_company_website(ticker, company)
        log("COMPANY WEBSITE", website)

        if not website:
            log("ERROR", "Website not found")
            raise ValueError(
                f"Could not determine the official company website for '{company}'."
            )

        candidates = self.find_website_annual_report_candidates(website)
        log("CANDIDATES FOUND", len(candidates))

        if not candidates:
            log("ERROR", "No annual report links found")
            raise ValueError(f"No annual report link found for '{company}'.")

        deduped_candidates = list({c["url"]: c for c in candidates}.values())
        log("DEDUPED CANDIDATES", len(deduped_candidates))

        # 🔥 FILTER FIRST
        filtered_candidates = [c for c in deduped_candidates if is_annual_report(c)]
        log("FILTERED REPORTS", len(filtered_candidates))

        # 🔥 SELECT BEST
        if filtered_candidates:
            best_candidate = max(filtered_candidates, key=self.score_report_candidate)
        else:
            best_candidate = max(deduped_candidates, key=self.score_report_candidate)

        log("BEST REPORT SELECTED", best_candidate)

        result = {
            "query": company_name,
            "matched_symbol": symbol,
            "matched_ticker": ticker,
            "exchange": best_match["exchange"],
            "matched_company": company,
            "report_title": best_candidate.get("title"),
            "report_url": best_candidate.get("url"),
            "report_year": best_candidate.get("year"),
            "downloaded": False,
        }

        if download:
            log("START DOWNLOAD", best_candidate.get("url"))
            result.update(self.download_report(best_candidate, symbol))
            log("DOWNLOAD COMPLETE", result.get("local_path"))

        log("FINAL RESULT", result)

        return result

    def get_company_website(self, ticker: str, company_name: str | None = None) -> str | None:
        website = None
        if yf is not None:
            try:
                self._apply_rate_limit()
                time.sleep(0.5)
                ticker_obj = yf.Ticker(ticker)
                website = self.safe_yahoo_info(ticker_obj).get("website")
            except Exception as e:
                print(f"Warning: Could not fetch website for {ticker} from yfinance: {e}")

        if not website:
            print(f"yfinance website lookup failed. Searching DuckDuckGo fallback for ticker: {ticker}, company: {company_name}")
            
            # 1. Try with specific company name if available (highly specific, e.g. "Infosys Limited")
            if company_name:
                website = self._search_website_fallback(company_name)
                
            # 2. Try with ticker name (e.g. "INFY")
            if not website:
                clean_name = ticker.split(".")[0]
                website = self._search_website_fallback(clean_name)

        return website

    def _search_website_fallback(self, query: str) -> str | None:
        try:
            url = f"https://html.duckduckgo.com/html/?q={query}+official+website"
            response = requests.get(url, headers=BASE_HEADERS, timeout=15, verify=False)
            if response.status_code == 200:
                soup = BeautifulSoup(response.text, "html.parser")
                links = soup.select("a.result__url")
                for link in links:
                    href = link.get("href", "")
                    if "uddg=" in href:
                        from urllib.parse import parse_qs, unquote
                        parsed_href = urlparse(href)
                        query_params = parse_qs(parsed_href.query)
                        real_url = query_params.get("uddg", [None])[0]
                        if real_url:
                            domain = urlparse(real_url).netloc.lower()
                            # Exclude search engines, ads, directories, and corporate aggregators
                            if not any(x in domain for x in ["duckduckgo.com", "google.com", "bing.com", "wikipedia.org", "yahoo.com", "moneycontrol.com", "screener.in", "reuters.com", "bloomberg.com", "linkedin.com", "nseindia.com", "bseindia.com"]):
                                return f"https://{domain}"
            return None
        except Exception as e:
            print(f"Fallback website search failed: {e}")
            return None

    def get_yahoo_basic_financials(
        self,
        best_match: dict[str, Any],
        preferred_exchange: str | None = None,
    ) -> dict[str, Any]:
        ticker = best_match["ticker"]
        symbol = best_match["symbol"]
        
        try:
            self._apply_rate_limit()
            time.sleep(0.5)
            ticker_obj = yf.Ticker(ticker)
            info = self.safe_yahoo_info(ticker_obj)
            fast_info = self.safe_yahoo_fast_info(ticker_obj)
            history = ticker_obj.history(period="1y")
        except requests.exceptions.HTTPError as e:
            if e.response.status_code == 429:
                raise ValueError(f"Rate limited while fetching data for {ticker}. Please try again in a few minutes.")
            raise
        except Exception as e:
            print(f"Warning: Error fetching data for {ticker}: {e}")
            raise ValueError(f"Unable to fetch market data for {ticker}.")

        last_price = fast_info.get("lastPrice") or info.get("currentPrice")
        open_price = fast_info.get("open") or info.get("open")
        previous_close = (
            fast_info.get("previousClose")
            or fast_info.get("regularMarketPreviousClose")
            or info.get("previousClose")
        )
        day_high = fast_info.get("dayHigh") or info.get("dayHigh")
        day_low = fast_info.get("dayLow") or info.get("dayLow")
        year_high = fast_info.get("yearHigh") or info.get("fiftyTwoWeekHigh")
        year_low = fast_info.get("yearLow") or info.get("fiftyTwoWeekLow")
        last_volume = fast_info.get("lastVolume") or info.get("volume")

        change = None
        percent_change = None
        if last_price is not None and previous_close not in (None, 0):
            change = last_price - previous_close
            percent_change = (change / previous_close) * 100

        daily_traded_value = None
        if last_price is not None and last_volume is not None:
            daily_traded_value = (last_price * last_volume) / 1e7

        if history.empty and not info and last_price is None:
            raise ValueError(f"No market data found for '{ticker}'.")

        return {
            "query": best_match.get("symbol_info") or symbol,
            "matched_symbol": symbol,
            "matched_ticker": ticker,
            "exchange": best_match["exchange"],
            "matched_company": info.get("longName") or info.get("shortName") or best_match.get("symbol_info"),
            "industry": info.get("industryDisp") or info.get("industry"),
            "sector": info.get("sectorDisp") or info.get("sector"),
            "basic_industry": info.get("industryDisp") or info.get("industry"),
            "series": "EQ" if best_match["exchange"] == "BSE" else None,
            "status": "Listed",
            "listing_date": None,
            "last_update_time": None,
            "last_price": last_price,
            "change": change,
            "percent_change": percent_change,
            "open": open_price,
            "previous_close": previous_close,
            "day_high": day_high,
            "day_low": day_low,
            "week_52_high": year_high,
            "week_52_low": year_low,
            "pe_ratio": info.get("trailingPE"),
            "sector_pe": None,
            "face_value": None,
            "issued_size": fast_info.get("shares") or info.get("sharesOutstanding"),
            "market_cap_cr": (fast_info.get("marketCap") or info.get("marketCap")) / 1e7
            if (fast_info.get("marketCap") or info.get("marketCap")) is not None
            else None,
            "free_float_market_cap_cr": None,
            "daily_traded_value_cr": daily_traded_value,
            "daily_traded_volume_lakh": (last_volume / 1e5) if last_volume is not None else None,
            "annual_volatility": None,
            "delivery_percent": None,
            "extended_fundamentals": self.get_extended_fundamentals(ticker),
            "all_matches": self.search_company(
                best_match.get("symbol_info") or symbol,
                preferred_exchange=preferred_exchange,
            )[:5],
        }

    def find_website_annual_report_candidates(self, website: str) -> list[dict[str, Any]]:

        candidates: list[dict[str, Any]] = []
        base_url = self.normalize_url(website)

        log("START CRAWLING", base_url)

        # ✅ START WITH BASE URL
        pages_to_visit = [base_url]

        # 🔥 IMPORTANT FIX: FORCE COMMON INVESTOR PAGES
        common_paths = [
            "/investor",
            "/investors",
            "/investor-relations",
            "/financials",
            "/annual-report",
            "/reports",
            "/investor-relations/financials",
        ]

        for path in common_paths:
            full_url = base_url.rstrip("/") + path
            if full_url not in pages_to_visit:
                pages_to_visit.append(full_url)

        visited: set[str] = set()
        domain = urlparse(base_url).netloc

        # 🔥 Increased depth
        while pages_to_visit and len(visited) < 30:
            page_url = pages_to_visit.pop(0)

            if page_url in visited:
                continue

            visited.add(page_url)
            log("VISITING PAGE", page_url)

            try:
                response = self._make_request_with_retry(
                    "GET", page_url, timeout=20
                )
            except requests.RequestException as e:
                log("REQUEST FAILED", str(e))
                continue

            soup = BeautifulSoup(response.text, "html.parser")

            for anchor in soup.select("a[href]"):
                href = urljoin(page_url, anchor.get("href"))
                text = anchor.get_text(" ", strip=True)

                combined = f"{href} {text}".lower()
                parsed = urlparse(href)

                # 🚫 Skip external domains (with subdomain and PDF relaxation)
                def _is_same_domain(netloc1: str, netloc2: str) -> bool:
                    if not netloc1 or not netloc2:
                        return False
                    n1 = netloc1.split(":")[0].lower()
                    n2 = netloc2.split(":")[0].lower()
                    if n1.startswith("www."):
                        n1 = n1[4:]
                    if n2.startswith("www."):
                        n2 = n2[4:]
                    parts1 = n1.split(".")
                    parts2 = n2.split(".")
                    base1 = ".".join(parts1[-2:]) if len(parts1) >= 2 else n1
                    base2 = ".".join(parts2[-2:]) if len(parts2) >= 2 else n2
                    return base1 == base2

                is_pdf = href.lower().endswith(".pdf")
                if parsed.netloc and not _is_same_domain(parsed.netloc, domain) and not is_pdf:
                    continue

                # ✅ STRONG REPORT DETECTION
                if any(keyword in combined for keyword in REPORT_KEYWORDS):
                    normalized_url = href.split("#", 1)[0]

                    log("REPORT FOUND", normalized_url)

                    candidates.append({
                        "source": "company_website",
                        "title": text or "Annual Report",
                        "url": normalized_url,
                        "date": None,
                        "year": self.extract_year(text, normalized_url),
                    })

                    # Crawl deeper if not a file
                    if (
                        normalized_url not in visited
                        and normalized_url not in pages_to_visit
                        and not normalized_url.lower().endswith((".pdf", ".zip"))
                    ):
                        pages_to_visit.insert(0, normalized_url)

                # ✅ DIRECT FILE DETECTION
                if self.is_direct_report_file(text, href):
                    normalized_url = href.split("#", 1)[0]

                    log("DIRECT FILE FOUND", normalized_url)

                    candidates.append({
                        "source": "company_website",
                        "title": text or Path(urlparse(normalized_url).path).name,
                        "url": normalized_url,
                        "date": None,
                        "year": self.extract_year(text, normalized_url, page_url),
                    })

                # 🔍 ADD MORE RELEVANT PAGES
                if (
                    href.startswith(("http://", "https://"))
                    and "#" not in href
                    and "mailto:" not in href
                    and "javascript:" not in href.lower()
                    and any(keyword in combined for keyword in SEARCH_PAGE_KEYWORDS)
                    and href not in visited
                    and href not in pages_to_visit
                ):
                    pages_to_visit.append(href)
                    log("ADDED TO QUEUE", href)

        # 🔍 DEBUG IF NOTHING FOUND
        if not candidates:
            log("DEBUG - NO REPORT FOUND, VISITED", visited)

        log("CRAWLING COMPLETE", f"{len(candidates)} candidates found")

        return candidates

    def download_report(self, candidate: dict[str, Any], symbol: str) -> dict[str, Any]:
        DOWNLOADS_DIR.mkdir(parents=True, exist_ok=True)

        response = self._make_request_with_retry(
            "GET", candidate["url"], timeout=40, stream=True
        )

        extension = self.resolve_extension(candidate["url"], response.headers.get("Content-Type"))
        base_name = self.slugify(
            f"{symbol}_{candidate.get('year') or 'latest'}_{candidate.get('title') or 'annual_report'}"
        )
        file_path = DOWNLOADS_DIR / f"{base_name}{extension}"

        with file_path.open("wb") as file_obj:
            for chunk in response.iter_content(chunk_size=8192):
                if chunk:
                    file_obj.write(chunk)

        return {
            "downloaded": True,
            "local_path": str(file_path.resolve()),
            "file_name": file_path.name,
            "file_size_bytes": file_path.stat().st_size,
        }

    @staticmethod
    def normalize_url(url: str) -> str:
        if not url.startswith(("http://", "https://")):
            return f"https://{url}"
        return url

    @staticmethod
    def extract_year(*values: Any) -> int | None:
        years = []
        current_year = datetime.now().year

        for value in values:
            if not value:
                continue

            matches = re.findall(r"(20\d{2})", str(value))
            for y in matches:
                y = int(y)
                if 2000 <= y <= current_year:
                    years.append(y)

        return max(years) if years else None

    @staticmethod
    def parse_announcement_date(value: str | None) -> datetime:
        if not value:
            return datetime.min
        try:
            return datetime.strptime(value, "%d-%b-%Y %H:%M:%S")
        except ValueError:
            return datetime.min

    @staticmethod
    def score_report_candidate(candidate: dict[str, Any]) -> tuple[int, int, int, int, int]:
        title = str(candidate.get("title", "")).lower()
        url = str(candidate.get("url", "")).lower()
        year = candidate.get("year") or 0

        return (
            year,
            int("annual report" in title),
            int("integrated annual report" in title),  # stricter
            int(url.endswith(".pdf")),
            -len(title),  # shorter titles preferred (less noise)
        )

    @staticmethod
    def score_report_candidate(candidate: dict[str, Any]) -> tuple[int, int, int, int, int]:
        title = str(candidate.get("title", "")).lower()
        url = str(candidate.get("url", "")).lower()
        year = candidate.get("year") or 0

        return (
            year,
            int("annual report" in title),
            int("integrated annual report" in title),  # stricter
            int(url.endswith(".pdf")),
            -len(title),  # shorter titles preferred (less noise)
        )

    @staticmethod
    def resolve_extension(url: str, content_type: str | None) -> str:
        path = urlparse(url).path.lower()
        if path.endswith(".pdf"):
            return ".pdf"
        if path.endswith(".zip"):
            return ".zip"
        if path.endswith(".html") or path.endswith(".htm"):
            return ".html"
        if content_type:
            if "pdf" in content_type.lower():
                return ".pdf"
            if "zip" in content_type.lower():
                return ".zip"
            if "html" in content_type.lower():
                return ".html"
        return ".bin"

    @staticmethod
    def slugify(value: str) -> str:
        cleaned = re.sub(r"[^a-zA-Z0-9]+", "_", value).strip("_").lower()
        return cleaned[:120] or "annual_report"

    @staticmethod
    def is_direct_report_file(text: str, href: str) -> bool:
        combined = f"{text} {href}".lower()
        return any(hint in combined for hint in DIRECT_REPORT_FILE_HINTS)

    @staticmethod
    def extract_major_holders(holders: Any) -> dict[str, Any]:
        if holders is None or getattr(holders, "empty", True):
            return {}

        mapping: dict[str, Any] = {}
        for row_name, row in holders.iterrows():
            mapping[str(row_name)] = row.get("Value")
        return mapping

    @staticmethod
    def extract_recent_dividends(dividends: Any, limit: int = 5) -> list[dict[str, Any]]:
        if dividends is None or getattr(dividends, "empty", True):
            return []

        recent = dividends.tail(limit)
        records = []
        
        # Handle both Series and DataFrame
        if hasattr(recent, 'ndim') and recent.ndim == 1:
            # It's a Series
            for date, value in recent.items():
                records.append(
                    {
                        "date": date.strftime("%d-%b-%Y"),
                        "dividend": value,
                    }
                )
        else:
            # It's a DataFrame
            for index, row in recent.iterrows():
                value = row.iloc[0] if hasattr(row, "iloc") else row
                records.append(
                    {
                        "date": index.strftime("%d-%b-%Y"),
                        "dividend": value,
                    }
                )
        return records

    @staticmethod
    def extract_statement_summary(
        statement: Any, row_map: dict[str, list[str]], periods: int = 4
    ) -> dict[str, dict[str, Any]]:
        if statement is None or getattr(statement, "empty", True):
            return {}

        limited = statement.iloc[:, :periods]
        summary: dict[str, dict[str, Any]] = {}

        for label, candidates in row_map.items():
            values = NSEStockFetcher.extract_row_values(limited, candidates)
            if values:
                summary[label] = values

        return summary

    @staticmethod
    def extract_row_values(statement: Any, candidates: list[str]) -> dict[str, Any]:
        for candidate in candidates:
            if candidate in statement.index:
                row = statement.loc[candidate]
                return {
                    column.strftime("%d-%b-%Y"): row[column]
                    for column in statement.columns
                }
        return {}

    def get_company_financials(
        self, company_name: str, preferred_exchange: str | None = None
    ) -> dict[str, Any]:
        matches = self.search_company(company_name, preferred_exchange=preferred_exchange)
        if not matches:
            raise ValueError(f"No Indian listed company found for '{company_name}'.")

        best_match = self.pick_best_match(
            company_name,
            matches,
            preferred_exchange=preferred_exchange,
        )
        symbol = best_match["symbol"]
        ticker = best_match["ticker"]

        if best_match["exchange"] == "BSE":
            financials = self.get_yahoo_basic_financials(
                best_match,
                preferred_exchange=preferred_exchange,
            )
            financials["query"] = company_name
            return financials

        quote = self.get_quote(symbol)
        trade_info = self.get_trade_info(symbol)
        extended = self.get_extended_fundamentals(ticker)

        info = quote.get("info", {})
        metadata = quote.get("metadata", {})
        price_info = quote.get("priceInfo", {})
        security_info = quote.get("securityInfo", {})
        industry_info = quote.get("industryInfo", {})
        market_book = trade_info.get("marketDeptOrderBook", {})
        trade_details = market_book.get("tradeInfo", {})

        return {
            "query": company_name,
            "matched_symbol": symbol,
            "matched_ticker": ticker,
            "exchange": best_match["exchange"],
            "matched_company": info.get("companyName") or best_match.get("symbol_info"),
            "industry": info.get("industry") or metadata.get("industry"),
            "sector": industry_info.get("sector"),
            "basic_industry": industry_info.get("basicIndustry"),
            "series": metadata.get("series"),
            "status": metadata.get("status"),
            "listing_date": metadata.get("listingDate") or info.get("listingDate"),
            "last_update_time": metadata.get("lastUpdateTime"),
            "last_price": price_info.get("lastPrice"),
            "change": price_info.get("change"),
            "percent_change": price_info.get("pChange"),
            "open": price_info.get("open"),
            "previous_close": price_info.get("previousClose"),
            "day_high": price_info.get("intraDayHighLow", {}).get("max"),
            "day_low": price_info.get("intraDayHighLow", {}).get("min"),
            "week_52_high": price_info.get("weekHighLow", {}).get("max"),
            "week_52_low": price_info.get("weekHighLow", {}).get("min"),
            "pe_ratio": metadata.get("pdSymbolPe"),
            "sector_pe": metadata.get("pdSectorPe"),
            "face_value": security_info.get("faceValue"),
            "issued_size": security_info.get("issuedSize"),
            "market_cap_cr": trade_details.get("totalMarketCap"),
            "free_float_market_cap_cr": trade_details.get("ffmc"),
            "daily_traded_value_cr": trade_details.get("totalTradedValue"),
            "daily_traded_volume_lakh": trade_details.get("totalTradedVolume"),
            "annual_volatility": trade_details.get("cmAnnualVolatility"),
            "delivery_percent": trade_info.get("securityWiseDP", {}).get(
                "deliveryToTradedQuantity"
            ),
            "extended_fundamentals": extended,
            "all_matches": matches[:5],
        }
