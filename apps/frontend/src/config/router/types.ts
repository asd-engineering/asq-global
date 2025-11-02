export type routeType = {
  path: string;
  name?: string;
  component?: any;
  children?: routeType[];
  localePath?: string;
  meta?: any;
  props?: any;
  redirect?: any;
  beforeEnter?: any;
  alias?: string;
};
