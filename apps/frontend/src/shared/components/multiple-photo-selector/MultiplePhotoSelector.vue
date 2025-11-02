<template>
  <div class="multiple-photo-selector-container">
    <div v-if="errorMessage || error" class="error-message">
      {{ errorMessage || error }}
    </div>
    <div
      :class="{ 'multiple-photo-selector': true }"
      @dragleave="dragLeave"
      @drop="drop"
      @dragover="dragOver"
    >
      <input
        ref="nativeInput"
        name="photoInput"
        type="file"
        multiple="multiple"
        hidden
        :accept="availableImageExtensions"
        @change="imagesSelected"
      />
      <div v-if="!images.length" class="bg">
        <img src="/img/common/bw_bg.png" alt="bg" />
      </div>
      <div v-if="images.length" class="images-container">
        <div
          :class="{
            advertised: true,
            dragover: advertisedDragover,
            error: advertisedImage ? advertisedImage.error : false
          }"
          :style="{
            'background-image': `url(${
              advertisedImage ? advertisedImage.src : ''
            })`
          }"
          @dragleave="advertisedDragLeave"
          @drop="advertisedDrop"
          @dragover="advertisedDragOver"
        >
          <span class="label">{{
            $t('components.multiple_photo_selector.label_advertised')
          }}</span>
          <div
            v-if="advertisedImage ? advertisedImage.uploading : false"
            class="loading"
          />
          <WMButton
            class="remove"
            type="button"
            @click="removeImage(advertisedImage)"
          >
            <i class="fa-solid fa-trash fa-sm" />
          </WMButton>
        </div>
        <div class="images">
          <div v-if="images.length > 1" class="info">
            {{
              $t(
                'components.multiple_photo_selector.label_drag_and_drop_advertised'
              )
            }}
          </div>
          <div
            v-for="(rowValue, rowIndex) in gridSize"
            :key="rowIndex"
            class="image-row"
          >
            <div
              v-for="(colValue, colIndex) in gridSize"
              :id="
                findNonAdvertisedImage(rowIndex, colIndex)
                  ? findNonAdvertisedImage(rowIndex, colIndex).uuid
                  : ''
              "
              :key="colIndex"
              :class="{
                image: true,
                drag: findNonAdvertisedImage(rowIndex, colIndex),
                border: !findNonAdvertisedImage(rowIndex, colIndex),
                error: findNonAdvertisedImage(rowIndex, colIndex)
                  ? findNonAdvertisedImage(rowIndex, colIndex).error
                  : false
              }"
              :style="{
                'background-image': `url(${
                  findNonAdvertisedImage(rowIndex, colIndex)
                    ? findNonAdvertisedImage(rowIndex, colIndex).src
                    : ''
                })`
              }"
              :draggable="findNonAdvertisedImage(rowIndex, colIndex)"
              @dragstart="onImageDragStart"
              @drop="onImageDrop($event, rowIndex, colIndex)"
            >
              <WMButton
                v-if="findNonAdvertisedImage(rowIndex, colIndex)"
                class="remove remove-small"
                type="button"
                @click="removeImage(findNonAdvertisedImage(rowIndex, colIndex))"
              >
                <i class="fa-solid fa-trash fa-xs" />
              </WMButton>
              <div
                v-if="
                  findNonAdvertisedImage(rowIndex, colIndex)
                    ? findNonAdvertisedImage(rowIndex, colIndex).uploading
                    : false
                "
                class="loading"
              />
            </div>
          </div>
        </div>
      </div>
      <WMButton
        :disabled="images.length >= 10"
        color="accent"
        icon-class-name="fa-solid fa-upload fa-xs"
        @click="selectPhotos"
      >
        <span style="margin-left: 5px">{{ mainButtonLabel }}</span>
      </WMButton>
      <p v-if="images.length < 10" class="info">
        {{ $t('components.multiple_photo_selector.label_drag_and_drop_info') }}
      </p>
    </div>
  </div>
</template>

<script lang="ts">
import {
  AVAILABLE_IMAGE_FORMATS,
  IMAGE_VALIDATION_ERRORS,
  AVAILABLE_IMAGE_EXTENSIONS
} from '@/shared/const';
import ImageModel from '@/shared/components/multiple-photo-selector/ImageModel';
import { generateGuid } from '@/util/utils';
import {
  defineComponent,
  ref,
  computed,
  watch,
  PropType,
  SetupContext
} from '@vue/composition-api';
import { getImageById } from '@/shared/api-modules/application.api';
import { Undefined } from '@/typings/global';
import { Translation } from '@/typings/general';

export default defineComponent({
  props: {
    value: {
      type: Array,
      default: () => []
    },
    onLoaded: {
      type: Function,
      default: () => {}
    },
    isShouldReset: {
      type: Boolean,
      default: false
    },
    error: {
      type: String,
      default: ''
    },
    mainButtonLabel: {
      type: [String, Object] as PropType<Translation>,
      default: ''
    },
    entityType: {
      type: String,
      default: ''
    }
  },
  setup(props: any, context: SetupContext) {
    const { root, emit } = context;
    const errorMessage = ref<string>('');
    const gridSize = 3;
    const images = ref([]);
    const nativeInput = ref<Undefined<HTMLInputElement>>();
    const dragover = ref<boolean>(false);
    const advertisedDragover = ref<boolean>(false);
    const advertisedImage = computed(() => {
      return images.value.find(image => image.advertised);
    });
    const nonAdvertisedImages = computed(() => {
      return images.value.filter(image => !image.advertised);
    });
    const availableImageExtensions = computed(() => {
      return AVAILABLE_IMAGE_EXTENSIONS.join(', ');
    });

    const processFiles = files => {
      if (files.length) {
        errorMessage.value = '';
      }
      let fileCount = 0;
      Array.from(files).forEach(file => {
        if (fileCount >= 10 || images.value.length >= 10) {
          errorMessage.value = root.$t('common.errors.image.image_max_photos');
          root.$scrollTo('.photo-selector', 1500);
          return;
        }
        const newFile = new ImageModel({ type: props.entityType });
        newFile.uuid = generateGuid();
        newFile.file = file;
        newFile.advertised = !images.value.length;
        fileCount += 1;
        images.value.push(newFile);
      });
    };
    watch(
      () => images.value.map(image => image.id),
      newValue => {
        if (newValue.every(el => el)) {
          emit(
            'input',
            images.value.filter(image => image.id).map(image => image.id)
          );
        }
      }
    );
    watch(
      () => images.value.map(image => image.error),
      newValue => {
        if (newValue.some(el => el)) {
          const value = newValue.find(el => el);
          switch (value) {
            // Remove unused validation after testing
            case IMAGE_VALIDATION_ERRORS.TOO_BIG:
              errorMessage.value = root.$t('common.errors.image.too_big');
              break;
            case IMAGE_VALIDATION_ERRORS.UNAVAILABLE_FORMAT: {
              const availableFormats = Object.keys(
                AVAILABLE_IMAGE_FORMATS
              ).join(', ');
              errorMessage.value = root.$t(
                'common.errors.image.image_wrong_format',
                { available_formats: availableFormats }
              );
              break;
            }
            case IMAGE_VALIDATION_ERRORS.WRONG_ASPECT_RATIO:
              errorMessage.value = root.$t(
                'common.errors.image.image_wrong_aspect_ratio'
              );
              break;
            case IMAGE_VALIDATION_ERRORS.WRONG_SIZE:
              errorMessage.value = root.$t(
                'common.errors.image.image_wrong_size'
              );
              break;
            default:
              // TODO: recheck
              console.log('Default case [false]');
              return false;
          }
          return true;
        }
      }
    );
    const removeImage = imageParam => {
      const imageIndex = images.value.findIndex(
        image => image.uuid === imageParam.uuid
      );
      if (images.value[imageIndex].advertised && images.value[imageIndex + 1]) {
        images.value[imageIndex + 1].advertised = true;
      }
      images.value.splice(imageIndex, 1);
      let errorImageFound = false;
      images.value.forEach(image => {
        if (image.error) {
          errorImageFound = true;
        }
      });
      if (!errorImageFound) {
        errorMessage.value = '';
      }
      emit(
        'input',
        images.value.filter(image => image.id).map(image => image.id)
      );
    };
    const setAdvertisedImageByUUID = uuid => {
      let advertisedImage;
      let advertisedImageIndex;
      images.value.forEach((image, index) => {
        const imageCopy = image;
        imageCopy.advertised = imageCopy.uuid.toString() === uuid.toString();
        if (imageCopy.advertised) {
          advertisedImage = imageCopy;
          advertisedImageIndex = index;
        }
      });
      images.value.splice(advertisedImageIndex, 1);
      images.value.unshift(advertisedImage);
      emit(
        'input',
        images.value.filter(image => image.id).map(image => image.id)
      );
    };
    const advertisedDrop = e => {
      e.preventDefault();
      advertisedDragover.value = false;
      if (e.dataTransfer.getData('text/plain')) {
        setAdvertisedImageByUUID(e.dataTransfer.getData('text/plain'));
      }
    };
    const selectPhotos = (): void => {
      if (images.value.length > 10) {
        errorMessage.value = root.$t('common.errors.image.image_max_photos');
        root.$scrollTo('.photo-selector', 1500);
        return;
      }
      nativeInput.value.click();
    };
    const findNonAdvertisedImage = (rowIndex, colIndex) => {
      return nonAdvertisedImages.value[rowIndex * gridSize + colIndex];
    };
    const onImageDragStart = (ev): void => {
      ev.dataTransfer.dropEffect = 'move';
      ev.dataTransfer.effectAllowed = 'move';
      ev.dataTransfer.setData('text/plain', ev.target.id);
    };
    const dragLeave = (): void => {
      dragover.value = false;
    };
    const onImageDrop = (ev, rowIndex, colIndex) => {
      const imageDrop = findNonAdvertisedImage(rowIndex, colIndex);
      if (!imageDrop) return;
      const imageDropIndex = images.value.findIndex(
        el => el.uuid === imageDrop.uuid
      );
      const imageID = ev.dataTransfer.getData('text/plain');
      const imageDrag = images.value.find(item => item.uuid === imageID);
      const imageDragIndex = images.value.findIndex(
        item => item.uuid === imageID
      );
      images.value.splice(imageDropIndex, 1, imageDrag);
      images.value.splice(imageDragIndex, 1, imageDrop);

      emit(
        'input',
        images.value.filter(image => image.id).map(image => image.id)
      );
    };
    const dragOver = (e): void => {
      e.preventDefault();
      dragover.value = true;
    };
    const advertisedDragLeave = (): void => {
      advertisedDragover.value = false;
    };
    const advertisedDragOver = (e): void => {
      e.preventDefault();
      advertisedDragover.value = true;
    };
    const imagesSelected = (): void => {
      processFiles(nativeInput.value.files);
      nativeInput.value.value = null;
    };
    const drop = (e): void => {
      e.preventDefault();
      dragover.value = false;
      processFiles(e.dataTransfer.files);
    };
    watch(
      () => props.value,
      async () => {
        const currentImageIds = images.value.map(image => image.id);
        let _images = [];
        for (const imageId of props.value) {
          const id =
            typeof imageId === 'object' && imageId !== null
              ? imageId.image_id
              : imageId;
          if (props.isShouldReset || !currentImageIds.includes(id)) {
            const image = await getImageById(id);
            if (image.detail !== 'not found') {
              const fileModel = new ImageModel();
              fileModel.url = image.image_url;
              fileModel.uuid = generateGuid();
              fileModel.id = id;
              fileModel.advertised =
                id === (props.value[0].image_id || props.value[0]);
              _images.push(fileModel);
            }
          }
        }
        if (_images.length > 0) {
          images.value = _images;
          props.onLoaded();
        }
      },
      { immediate: true }
    );
    return {
      advertisedDragover,
      advertisedImage,
      availableImageExtensions,
      errorMessage,
      gridSize,
      images,
      nativeInput,
      nonAdvertisedImages,
      advertisedDragLeave,
      advertisedDragOver,
      advertisedDrop,
      dragLeave,
      dragOver,
      drop,
      findNonAdvertisedImage,
      imagesSelected,
      onImageDragStart,
      onImageDrop,
      removeImage,
      selectPhotos
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.multiple-photo-selector-container {
  .error-message {
    padding: 12px 16px 12px 16px;
    background: var.$red-3;
    border-radius: 4px;
    margin-bottom: 14px;
  }
}

.multiple-photo-selector {
  border: 2px solid var.$dark-4;
  border-radius: 4px;
  padding: 22px;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;

  &.dragover {
    border: 2px solid var.$blue-1;
  }

  .bg {
    img {
      width: 270px;
    }
  }

  .loading {
    width: 24px;
    height: 24px;
    background-image: url('/img/common/loading.svg');
    background-size: cover;
    background-position: center center;
  }

  .remove {
    width: 32px;
    height: 32px;
    padding: 0;
    border-radius: 50%;
    background-color: var.$pink-bg;
    border: none;
    @include mixins.flex-center;
    cursor: pointer;

    &-small {
      width: 24px;
      height: 24px;
    }

    i {
      margin-right: 0;
      color: var.$red-1;
    }
  }

  .images-container {
    display: flex;
    flex-direction: column;
    width: 100%;
    margin-bottom: 10px;

    .advertised {
      position: relative;
      width: 100%;
      height: 420px;
      border-radius: 4px;
      background-size: cover;
      background-repeat: no-repeat;
      background-position: center center;
      box-sizing: border-box;

      &:hover {
        .remove {
          display: block;
        }
      }

      .remove {
        position: absolute;
        top: 6px;
        right: 6px;
        display: none;
      }

      .loading {
        position: absolute;
        top: 6px;
        left: 6px;
      }

      &.error {
        border: 2px solid var.$red-2;
      }

      &.dragover {
        opacity: 0.8;
        border: 2px solid var.$blue-1;
      }

      .label {
        position: absolute;
        left: 10px;
        bottom: 20px;
        color: var.$white;
        background-color: var.$blue-2;
        border-radius: 4px;
        height: 27px;
        padding: 0 9px;
        @include mixins.flex-center;
        @include mixins.font-12px-18lh-Bold-Upper;
      }
    }

    .images {
      width: 100%;
      display: flex;
      flex-direction: column;
      margin-top: 32px;

      .image-row {
        display: flex;
        width: 100%;
        margin-bottom: 12px;

        &:last-child {
          margin-bottom: 0;
        }

        .image {
          width: 100%;
          height: 120px;
          box-sizing: border-box;
          border-radius: 4px;
          background-size: cover;
          background-repeat: no-repeat;
          background-position: center center;
          position: relative;

          @include mixins.flex-center;

          &.drag {
            cursor: grab;
          }

          &.error {
            border: 2px solid var.$red-2;
          }

          &:hover {
            box-shadow: var.$shadow-dark-3;

            .remove {
              display: flex;
            }
          }

          &.border {
            border: 1px dashed var.$dark-3;

            &:hover {
              box-shadow: none;
            }
          }

          &:first-child {
            margin-right: 12px;
          }

          &:last-child {
            margin-left: 12px;
          }

          .remove {
            position: absolute;
            top: 6px;
            right: 6px;
            display: none;
          }

          .loading {
            position: absolute;
            top: 6px;
            left: 6px;
          }
        }
      }
    }
  }

  .secondary-button {
    margin-top: 48px;
    width: auto;
  }

  .info {
    text-align: center;
    margin-top: 16px;
    color: var.$dark-1;
    padding: 12px 16px 15px 16px !important;
    @include mixins.font-14px-20lh-Regular;
  }
}
</style>
