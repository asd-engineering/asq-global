const configurations = (state: any) => state.configurations;

const facilities = (state: any) => state.facilities;

const caterings = (state: any) => state.caterings;

const inclPrice = (state: any): number =>
  [...state.facilities, ...state.caterings].reduce(
    (sum, item) => sum + item.price * item.count,
    0
  );

const bookingState = (state: any): any => state;

export default {
  bookingState,
  caterings,
  configurations,
  facilities,
  inclPrice
};
