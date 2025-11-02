<template>
  <div>
    <div v-if="errorMessage" class="error-message">
      {{ errorMessage }}
    </div>
    <div v-if="value" class="avatar">
      <div class="avatar-wrap">
        <div v-if="isImageLoading" class="loader"></div>
        <img
          v-show="!isImageLoading"
          :src="`${value}?tr=w-${
            imageType !== 'organisation' ? 100 : $mq.phone ? 310 : 565
          },h-100,cm-pad_resize`"
          alt="Image"
          class="avatar-image"
          :class="{
            'avatar-dragging': isImageDragging,
            'organisation-image': imageType === 'organisation'
          }"
          @load="imageLoaded"
          @dragleave="dragLeavePhoto"
          @drop="dropPhotoToReplace"
          @dragover="dragOverPhoto"
          :width="imageType !== 'organisation' ? 100 : $mq.phone ? 310 : 565"
          :height="100"
        />
        <div class="avatar-remove" @click="removePhoto">
          <i class="fa-solid fa-xmark fa-xs avatar-remove__cross" />
        </div>
      </div>
      <WMButton
        data-gtm="upload_user_avatar_button"
        small
        color="accent"
        type="button"
        icon-class-name="fa-solid fa-upload fa-xs"
        @click="replacePhoto"
      >
        <span style="margin-left: 5px">{{
          $t('profile.avatar.upload_new_photo')
        }}</span>
      </WMButton>
    </div>
    <div v-else class="avatar">
      <div
        :class="{
          'avatar-dummy': true,
          'avatar-dragging': isImageDragging,
          'organisation-dummy': imageType === 'organisation'
        }"
        @click="uploadPhoto"
        @dragleave="dragLeavePhoto"
        @drop="dropPhotoToUpload"
        @dragover="dragOverPhoto"
      >
        <i
          v-if="imageType === 'avatar' || imageType === 'feedback'"
          class="fa-solid fa-user fa-lg normal"
        />
        <img
          v-else-if="imageType === 'organisation'"
          class="normal organisation-placeholder"
          src="/img/common/logo-placeholder.png"
          alt="Organisation logo"
          :width="200"
          :height="100"
        />
        <i class="fa-solid fa-upload fa-lg hover" />
      </div>
    </div>
    <input
      ref="photoInput"
      name="photoInput"
      type="file"
      hidden
      :accept="availableImageExtensions"
      @change="photoSelected"
    />
  </div>
</template>

<script lang="ts">
import {
  defineComponent,
  ref,
  watch,
  SetupContext
} from '@vue/composition-api';

import {
  AVAILABLE_IMAGE_FORMATS,
  IMAGE_VALIDATION_ERRORS,
  IMAGE_VALIDATION_RULES,
  AVAILABLE_IMAGE_MEDIA_TYPES,
  AVAILABLE_IMAGE_EXTENSIONS
} from '@/Account/const';
import {
  removeAvatar,
  removeOrgLogo,
  uploadImage
} from '@/shared/api-modules/application.api';
import { Undefined } from '@/typings/global'

enum ProcessState {
  SELECTING,
  SELECTED,
  UPLOADING,
  UPLOADED,
  REMOVING,
  REMOVED,
  REPLACING,
  REPLACED,
  CLEANING
}

export default defineComponent({
  props: {
    value: {
      type: String,
      default: ''
    },
    id: {
      type: Number,
      default: 0
    },
    memorizable: {
      type: Boolean,
      default: false
    },
    imageType: {
      type: String,
      default: 'avatar'
    }
  },
  setup(props: any, context: SetupContext) {
    const { root, emit } = context;
    const availableImageExtensions = AVAILABLE_IMAGE_EXTENSIONS.join(', ');

    const photoInput = ref<HTMLInputElement>(null);
    const isImageLoading = ref<boolean>(false);
    const isImageDragging = ref<boolean>(false);
    const errorCode = ref<string>('');
    const errorMessage = ref<string>('');
    const processStates = ref<ProcessState[]>([]);
    const imgId = ref<Undefined<number>>(undefined);

    const _loadImage = (imageUrl: string): void => {
      if (imageUrl) {
        isImageLoading.value = true;
      }
      emit('input', imageUrl);
    };

    const _terminateProcess = (): void => {
      processStates.value.push(ProcessState.CLEANING);
    };

    const _uploadImage = (): void => {
      if (!props.memorizable) {
        return;
      }

      if (props.imageType === 'feedback') {
        processStates.value.push(ProcessState.UPLOADED);
        return;
      }

      const fileModel = new FormData();

      fileModel.append('image', photoInput?.value?.files?.[0]);
      fileModel.append(
        'entity_type',
        props.imageType === 'avatar' ? 'ACCOUNT' : 'ORGANISATION'
      );
      if (props.id) {
        fileModel.append('entity_id', props.id.toString());
      }

      uploadImage(fileModel).then(
        response => {
          if (response.image_url) {
            _loadImage(response.image_url);
            imgId.value = response.image_id;
            processStates.value.push(ProcessState.UPLOADED);
          } else {
            _terminateProcess();
          }
        },
        error => {
          _terminateProcess();
        }
      );
    };

    const _removeImage = (): void => {
      if (!props.memorizable) {
        return;
      }

      if (props.imageType === 'feedback') {
        processStates.value.push(ProcessState.REMOVED);
        return;
      }

      if (props.imageType === 'organisation') {
        removeOrgLogo(props.id).then(
          () => processStates.value.push(ProcessState.REMOVED),
          error => {
            console.log('Photo removing error', error);
            _terminateProcess();
          }
        );
      } else {
        removeAvatar(props.id).then(
          () => processStates.value.push(ProcessState.REMOVED),
          error => {
            console.log('Photo removing error', error);
            _terminateProcess();
          }
        );
      }
    };

    const _prepareImage = (): void => {
      const file = photoInput?.value?.files?.[0];

      errorCode.value = '';
      if (photoInput?.value?.files?.length !== 1) {
        errorCode.value = IMAGE_VALIDATION_ERRORS.MORE_THAN_ONE;
      } else if (file && !AVAILABLE_IMAGE_MEDIA_TYPES.includes(file.type)) {
        errorCode.value = IMAGE_VALIDATION_ERRORS.UNAVAILABLE_FORMAT;
      } else if (file && file.size > IMAGE_VALIDATION_RULES.MAX_SIZE) {
        errorCode.value = IMAGE_VALIDATION_ERRORS.TOO_BIG;
      }

      const reader = new FileReader();
      reader.readAsDataURL(file);
      reader.onload = () => {
        if (typeof reader.result !== 'string') {
          _terminateProcess();
          return;
        }

        const imageUrl = reader.result;

        const image = new Image();
        image.src = imageUrl;
        image.onload = () => {
          if (errorCode.value) {
            _terminateProcess();
          } else {
            _loadImage(imageUrl);
            processStates.value.push(ProcessState.UPLOADING);
          }
        };
      };
      reader.onerror = error => {
        console.log('Photo loading error: ', error);
        _terminateProcess();
      };
    };

    const _stateReacting = (): void => {
      const states = processStates.value;
      if (!states.length) {
        return;
      }

      const lastState = states[states.length - 1];
      switch (lastState) {
        case ProcessState.SELECTING:
          photoInput.value?.click();
          break;
        case ProcessState.SELECTED:
          if (photoInput.value) {
            _prepareImage();
          } else {
            _terminateProcess();
          }
          break;
        case ProcessState.UPLOADING:
          if (states.includes(ProcessState.REPLACING)) {
            processStates.value.push(ProcessState.REMOVING);
          } else {
            _uploadImage();
          }
          break;
        case ProcessState.UPLOADED:
          if (states.includes(ProcessState.REPLACING)) {
            processStates.value.push(ProcessState.REPLACED);
          } else {
            emit('action', 'uploaded');
            emit('memorized', imgId.value);
            processStates.value.push(ProcessState.CLEANING);
          }
          photoInput.value.value = null;
          break;
        case ProcessState.REMOVING:
          if (!states.includes(ProcessState.REPLACING)) {
            _loadImage('');
          }
          _removeImage();
          break;
        case ProcessState.REMOVED:
          if (states.includes(ProcessState.REPLACING)) {
            _uploadImage();
          } else {
            emit('action', 'removed');
            emit('memorized');
            processStates.value.push(ProcessState.CLEANING);
          }
          break;
        case ProcessState.REPLACING:
          processStates.value.push(ProcessState.SELECTING);
          break;
        case ProcessState.REPLACED:
          emit('action', 'updated');
          emit('memorized', imgId.value);
          processStates.value.push(ProcessState.CLEANING);
          break;
        case ProcessState.CLEANING:
          processStates.value = [];
          break;
      }
    };

    const imageLoaded = (): void => {
      isImageLoading.value = false;
    };

    const uploadPhoto = (): void => {
      processStates.value = [ProcessState.SELECTING];
    };

    const replacePhoto = (): void => {
      processStates.value = [ProcessState.REPLACING];
    };

    const removePhoto = (): void => {
      processStates.value = [ProcessState.REMOVING];
    };

    const photoSelected = (): void => {
      processStates.value.push(ProcessState.SELECTED);
    };

    const dragLeavePhoto = (): void => {
      isImageDragging.value = false;
    };

    const _dropPhoto = (event: DragEvent): void => {
      event.preventDefault();
      isImageDragging.value = false;

      photoInput.value.files = event?.dataTransfer?.files;
    };

    const dropPhotoToUpload = (event: DragEvent): void => {
      _dropPhoto(event);
      processStates.value = [ProcessState.SELECTED];
    };

    const dropPhotoToReplace = (event: DragEvent) => {
      _dropPhoto(event);
      processStates.value = [ProcessState.REPLACING, ProcessState.SELECTED];
    };

    const dragOverPhoto = (event: DragEvent) => {
      event.preventDefault();
      isImageDragging.value = true;
    };

    watch(processStates, () => _stateReacting(), { immediate: true });

    watch(
      () => props.memorizable,
      () => {
        if (props.memorizable) {
          _stateReacting();
        }
      },
      { immediate: true }
    );

    watch(
      errorCode,
      code => {
        switch (code) {
          case IMAGE_VALIDATION_ERRORS.MORE_THAN_ONE:
            errorMessage.value = root
              .$t('common.errors.image.more_than_one_image')
              .toString();
            break;
          case IMAGE_VALIDATION_ERRORS.TOO_BIG:
            errorMessage.value = root
              .$t('common.errors.image.too_big')
              .toString();
            break;
          case IMAGE_VALIDATION_ERRORS.UNAVAILABLE_FORMAT: {
            const availableFormats = Object.keys(AVAILABLE_IMAGE_FORMATS).join(
              ', '
            );
            errorMessage.value = root
              .$t('common.errors.image.image_wrong_format', {
                available_formats: availableFormats
              })
              .toString();
            break;
          }
          default:
            errorMessage.value = '';
        }

        emit('validated', errorMessage.value);
      },
      { immediate: true }
    );

    return {
      availableImageExtensions,
      errorMessage,
      isImageDragging,
      isImageLoading,
      photoInput,
      dragLeavePhoto,
      dragOverPhoto,
      dropPhotoToReplace,
      dropPhotoToUpload,
      imageLoaded,
      photoSelected,
      removePhoto,
      replacePhoto,
      uploadPhoto
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';

.error-message {
  padding: 12px 16px 12px 16px;
  background: var.$red-3;
  border-radius: 4px;
  margin-bottom: 14px;
}
.avatar {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;

  &-wrap {
    position: relative;
    margin-bottom: 20px;
  }
  &-remove {
    position: absolute;
    top: 0;
    right: 0;
    width: 26px;
    height: 26px;
    display: flex;
    justify-content: center;
    align-items: center;
    background: var.$red-1;
    border-radius: 50%;
    cursor: pointer;

    &__cross {
      color: var.$white;
    }
    &:hover {
      box-shadow: var.$shadow-dark-2;
    }
    &:active {
      box-shadow: none;
      background: var.$red-2;
    }
  }
  &-image {
    border-radius: 50%;
    vertical-align: middle;
  }
  &-dummy {
    color: var.$dark-3;
    background-color: var.$blue-4;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 50px;
    width: 100px;
    height: 100px;
    border-radius: 50%;
    cursor: pointer;
    .organisation-placeholder {
      width: 80%;
    }
    .hover {
      display: none;
      position: absolute;
    }
    &:hover {
      background-color: var.$blue-1;
      box-shadow: var.$shadow-dark-2;
      color: var.$white;
      .hover {
        display: block;
      }
      .normal {
        display: none;
      }
    }
  }
  .organisation-dummy {
    background-color: var.$dark-3;
    border-radius: 5px;
    width: 200px;
    margin-bottom: 30px;
  }
  .organisation-image {
    margin: auto;
    border-radius: 0;
    width: 100%;
  }
  &-dragging {
    box-shadow: 0 0 0 2px var.$blue-1;
  }
  .ui-button {
    margin-top: 12px;
  }
  .loader {
    border: 15px solid var.$gray-border;
    border-radius: 50%;
    width: 70px;
    height: 70px;
    animation: spin 2s linear infinite;
  }
  @keyframes spin {
    0% {
      transform: rotate(0deg);
    }
    100% {
      transform: rotate(360deg);
    }
  }
}
</style>
