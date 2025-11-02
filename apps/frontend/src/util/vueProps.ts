export function EnumProp<T extends string | number>(e: Record<T, any>, d?: T) {
  return {
    default: d,
    validator(v: T) {
      return e[v] !== undefined;
    }
  };
}
