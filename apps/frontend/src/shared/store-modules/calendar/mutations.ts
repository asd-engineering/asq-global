const SET_CURRENT_DAY = (
  state: any,
  { day, week }: { day: string; week: number }
): void => {
  state.currentDay = day;
  state.currentWeekNumber = week;
};

const SET_SELECTED_CALENDAR_DAY = (state: any, day: string): void => {
  state.selectedDay = day;
};

const CLEAR_DATE_INFO = (state: any): void => {
  state.currentDay = '';
  state.currentWeekNumber = null;
};

export default {
  CLEAR_DATE_INFO,
  SET_CURRENT_DAY,
  SET_SELECTED_CALENDAR_DAY
};
