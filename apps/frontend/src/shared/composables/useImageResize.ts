import { ref, Ref, watch } from '@vue/composition-api';
import { Nullable } from '@/typings/global';

type UseImageResizeOptions = {
  beginResizingAt: number;
  defaultHeight?: number;
  defaultWidth?: number;
  resizeHeight?: boolean;
  widthModificator: number;
};

export default function useImageResize(
  targetImage: Ref<Nullable<HTMLElement>>,
  options: UseImageResizeOptions
): {
  imageHeight: Ref<number>;
  imageWidth: Ref<number>;
  onScreenResize: () => void;
} {
  const imageHeight: Ref<number> = ref<number>(options?.defaultHeight || 0);
  const imageWidth: Ref<number> = ref<number>(options?.defaultWidth || 0);

  watch(
    () => targetImage.value,
    el => {
      if (!options?.resizeHeight) return;

      if (el) {
        // Add load event listener to the image
        el.onload = (): void => {
          // Set the height once the image has loaded
          imageHeight.value = el.height;
        };

        // If the image is already loaded (e.g., cached), set the height immediately
        if (el.complete && el.naturalHeight !== 0) {
          imageHeight.value = el.height;
        }
      }
    },
    { immediate: true }
  );

  /**
   * @description Adjust image width and height on screen size change.
   */
  const onScreenResize = (): void => {
    if (window.innerWidth < options.beginResizingAt) {
      imageWidth.value = window.innerWidth - options.widthModificator;
    }

    if (
      options?.resizeHeight &&
      targetImage.value &&
      targetImage.value.height
    ) {
      imageHeight.value = targetImage.value.height;
    }
  };

  return {
    imageHeight,
    imageWidth,
    onScreenResize
  };
}

export type UseImageResizeReturn = ReturnType<typeof useImageResize>;
