import { momentObj } from '@/util/dates';
import { DATE_FORMATS } from '@/Calendar/const';
import { Moment } from 'moment';

const currentDay = (state: any): any => state.currentDay;
const selectedDay = (state: any): any => state.selectedDay;

const currentWeekNumber = (state: any): number => state.currentWeekNumber;

interface WeekDay {
  name: string;
  active: boolean;
  formatedName: string;
  weekDay: number;
}

const days = (state: any): WeekDay[] => {
  const weekDays: WeekDay[] = [];
  const today: Moment = momentObj(state.currentDay);
  const weekDayPointer: Moment = today.startOf('isoWeek');
  weekDays.push({
    name: weekDayPointer.format(DATE_FORMATS.weekModeTitle),
    active: weekDayPointer.isSame(new Date(), 'd'),
    formatedName: weekDayPointer.format(DATE_FORMATS.calendarCore),
    weekDay: 1
  });
  for (let i: number = 1; i < 7; i += 1) {
    weekDayPointer.add(1, 'd');
    weekDays.push({
      name: weekDayPointer.format(DATE_FORMATS.weekModeTitle),
      formatedName: weekDayPointer.format(DATE_FORMATS.calendarCore),
      active: weekDayPointer.isSame(new Date(), 'd'),
      weekDay: weekDayPointer.isoWeekday()
    });
  }
  return weekDays;
};

const statuses = (state: any) => state.RESERVATION_STATUS;

export default {
  currentDay,
  currentWeekNumber,
  days,
  selectedDay,
  statuses
};
