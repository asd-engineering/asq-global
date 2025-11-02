<template>
  <ModalPopup @close="$emit('close')">
    <h1>{{ $t('onboarding.venue.modal.restore_title') }}</h1>
    <div class="modal-result-popup">
      <p class="info">{{ $t('onboarding.venue.modal.restore_info') }}</p>
      <div class="action">
        <WMButton
          small
          icon-class-name="fa-solid fa-rotate fa-sm"
          @click="$emit('restore')"
        >
          <span style="margin-left: 5px">
            {{ $t('onboarding.venue.modal.restore_btn_label') }}
          </span>
        </WMButton>
        <WMButton
          small
          color="accent"
          icon-class-name="fa-solid fa-arrow-left fa-sm"
          @click="$emit('close')"
        >
          <span style="margin-left: 5px">
            {{ $t('onboarding.venue.modal.cancel_btn_label') }}</span
          >
        </WMButton>
      </div>
    </div>
  </ModalPopup>
</template>

<script lang="ts">
import ModalPopup from '@/shared/components/ModalPopup.vue';

export default {
  components: {
    ModalPopup
  }
};
</script>
<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.modal-popup ::v-deep {
  .modal {
    padding: 60px 29px 21px 29px;
    .action {
      display: flex;
      justify-content: space-around;
      button {
        width: 120px;
      }
    }
  }
}

h1 {
  text-align: center;
  @include mixins.font-28px-38lh-Black;
}
</style>
