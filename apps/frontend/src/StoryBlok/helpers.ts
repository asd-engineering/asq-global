import { Nullable } from '@/typings/global';

export const applyCMSImageFilters = (
  baseImageUrl: string,
  width: number,
  height: Nullable<number> = 0,
  transformToWebp: boolean = true
): string => {
  return `${baseImageUrl}/m/${width}x${height}${transformToWebp ? '/filters:format(webp)' : ''}`;
};
