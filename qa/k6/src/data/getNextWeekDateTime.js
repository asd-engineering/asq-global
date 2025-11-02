function getNextWeekDate(date, day_in_week) {
  let ret = new Date(date||new Date());
  ret.setDate(ret.getDate() + (day_in_week - 1 - ret.getDay() + 7) % 7 + 1);
  return ret;
}
export const getNextWeekDateTime = (time, day) => getNextWeekDate(new Date(), day).toISOString().substring(0, 10) + " " + time; 