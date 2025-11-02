<template>
  <div class="delete-confirmation">
    <div class="delete-container">
      <div class="close" @click="closePopup">
        <i class="fa-solid fa-xmark fa-lg" />
      </div>
      <h1 class="header">
        {{ $t('components.delete_confirmation.label_header') }}
      </h1>
      <p class="description">
        {{ description }}
      </p>
      <div class="buttons">
        <WMButton
          :color="actionButtonType"
          small
          :icon-class-name="actionButtonIconClass"
          @click="remove"
        >
          <span style="margin-left: 5px">{{ actionButtonText }}</span>
        </WMButton>
        <WMButton
          small
          color="accent"
          icon-class-name="fa-solid fa-arrow-left fa-sm"
          @click="closePopup"
        >
          <span style="margin-left: 5px">{{
            $t('components.delete_confirmation.button_label_back')
          }}</span>
        </WMButton>
      </div>
    </div>
  </div>
</template>

<script lang="ts">
import { defineComponent, PropType } from '@vue/composition-api';
import { Translation } from '@/typings/general';

export default defineComponent({
  props: {
    actionButtonText: {
      type: [String, Object] as PropType<Translation>,
      default: 'Remove'
    },
    description: {
      type: [String, Object] as PropType<Translation>,
      default: ''
    },
    actionButtonType: {
      type: String,
      default: 'danger'
    },
    actionButtonIconClass: {
      type: String,
      default: 'fa-solid fa-trash fa-sm'
    }
  },
  setup(_, { emit }) {
    const closePopup = (): void => {
      emit('close');
    };
    const remove = (): void => {
      emit('close');
      emit('remove');
    };

    return {
      closePopup,
      remove
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.delete-confirmation {
  position: fixed;
  top: 0;
  left: 0;
  z-index: 9999;
  width: 100%;
  height: 100%;
  background-color: rgba(var.$dark-1, 0.8);
  @include mixins.flex-center;

  .delete-container {
    background-color: var.$white;
    border-radius: 4px;
    text-align: center;
    position: relative;
    padding: 40px 60px;
    max-width: 700px;

    .header {
      margin-bottom: 16px;
      @include mixins.font-28px-38lh-Black;
    }

    .description {
      color: var.$dark-2;
      @include mixins.font-18px-24lh-Regular;
      margin-bottom: 48px;
      text-align: center;
    }

    .close {
      padding: 0;
      border: 0;
      position: absolute;
      top: 10px;
      right: 10px;
      cursor: pointer;
      background-color: transparent;

      i {
        color: var.$dark-3;
      }
    }

    .buttons {
      margin-top: 20px;
      display: flex;
      justify-content: space-around;
      .ui-button {
        height: 46px;
        flex-basis: 260px;
        flex-shrink: 2;
      }
      .accent {
        margin-left: 20px;
      }
    }
    @media #{var.$small-s} {
      .buttons {
        flex-direction: column;

        .ui-button {
          width: 100%;
          margin-bottom: 15px;
          flex-shrink: 0;
          flex-basis: unset;

          &:last-child {
            margin-left: 0;
          }
        }
      }
    }
  }
  @media #{var.$small} {
    .delete-container {
      padding: 40px 20px;
    }
  }
}
</style>
