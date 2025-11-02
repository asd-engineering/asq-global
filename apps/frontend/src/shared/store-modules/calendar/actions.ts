import { getWeekDay } from '@/util/dates';

const clearDateInfo = ({ commit }: { commit: Function }): void => {
  commit('CLEAR_DATE_INFO');
};

const setCurrentDay = ({ commit }: { commit: any }, day: string): void => {
  const week = getWeekDay(day);
  commit('SET_CURRENT_DAY', { day, week });
};

const setSelectedCalendarDay = (
  { commit }: { commit: any },
  day: string
): void => {
  commit('SET_SELECTED_CALENDAR_DAY', day);
};

export default {
  clearDateInfo,
  setSelectedCalendarDay,
  setCurrentDay
};
