<template>
  <ModalPopup
    v-if="value"
    v-scroll-lock="value"
    @close="
      $emit('cancelPreSave');
      $emit('input', false);
    "
  >
    <div class="modal-result-popup">
      <h1 class="header">
        {{ $t('common.preSaveActionModal.title') }}
      </h1>
      <p class="info">{{ modalInfoText }}</p>
      <div class="buttons">
        <WMButton
          straight
          color="accent"
          icon-class-name="fa-solid fa-check fa-lg"
          @click="
            $emit('continuePreSave');
            $emit('input', false);
          "
        >
          <span style="margin-left: 5px">{{ $t('common.yes') }}</span>
        </WMButton>
        <WMButton
          straight
          color="accent"
          icon-class-name="fa-solid fa-xmark fa-lg"
          @click="
            $emit('cancelPreSave');
            $emit('input', false);
          "
        >
          <span style="margin-left: 5px">{{ $t('common.no') }}</span>
        </WMButton>
      </div>
    </div>
  </ModalPopup>
</template>

<script lang="ts">
import ModalPopup from '@/shared/components/ModalPopup.vue';
import {
  defineComponent,
  ref,
  watch,
  SetupContext
} from '@vue/composition-api';
import { PRE_SAVE_ACTION_TYPES } from '@/util/preSaveActions';

export default defineComponent({
  components: {
    ModalPopup
  },
  props: {
    actionType: {
      type: String,
      default: ''
    },
    value: {
      type: Boolean,
      default: false
    }
  },
  setup(props: any, context: SetupContext) {
    const { root } = context;
    const modalInfoText = ref<string>('');

    watch(
      () => props.actionType,
      () => {
        if (props.actionType) {
          if (props.actionType === PRE_SAVE_ACTION_TYPES.BOOKING) {
            modalInfoText.value = root.$i18n
              .t('common.preSaveActionModal.info.book') as string;
          } else if (props.actionType === PRE_SAVE_ACTION_TYPES.COUPON_CODE) {
            modalInfoText.value = root.$i18n
              .t('common.preSaveActionModal.info.coupon') as string;
          } else if (props.actionType === PRE_SAVE_ACTION_TYPES.CHAT) {
            modalInfoText.value = root.$i18n.t(
              'common.preSaveActionModal.info.chat'
            );
          } else if (
            props.actionType === PRE_SAVE_ACTION_TYPES.SPACE_ACTIVATION
          ) {
            modalInfoText.value = root.$i18n.t(
              'common.preSaveActionModal.info.space_activation'
            );
          }
        }
      },
      { immediate: true }
    );

    return {
      modalInfoText
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.modal-result-popup {
  .header {
    text-align: center;
  }
}

.modal-popup ::v-deep {
  .modal {
    width: 420px;
    padding: 47px 0 0 !important;

    h1 {
      text-align: center;
      @include mixins.font-28px-38lh-Black;
    }

    .buttons {
      padding: 28px 0;
      button:first-child {
        margin-bottom: 20px;
      }
    }
  }
}
</style>
