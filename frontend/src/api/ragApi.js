import api from './axios';

export const queryChat = async (query, companyName, year, sectionFilter = null) => {
  const response = await api.post('/chat', {
    query: query,
    company_name: companyName,
    year: year,
    section: sectionFilter,
  });
  return response.data;
};

export const searchContextOnly = async (query, companyName, year, sectionFilter = null) => {
  const response = await api.post('/search-context', {
    query: query,
    company_name: companyName,
    year: year,
    section: sectionFilter,
  });
  return response.data;
};
