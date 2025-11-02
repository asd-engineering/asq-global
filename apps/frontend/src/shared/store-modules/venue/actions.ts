import { getAllCategories } from '@/shared/api-modules/application.api';

const getCategories = async ({ commit }: { commit: any }): Promise<void> => {
  const categories: any[] = await getAllCategories();
  commit('SET_ACTIVITIES', categories);
};

const clearVenues = ({ commit }: { commit: any }): void =>
  commit('CLEAR_VENUES');

export default {
  getCategories,
  clearVenues
};
