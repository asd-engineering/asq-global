<template>
  <ModalPopup @close="$emit('close')">
    <!-- eslint-disable vue/no-v-html -->
    <h1 v-html="$t('onboarding.organisation_created_popup.label_header')" />
    <!-- eslint-enable -->
    <div class="modal-result-popup">
      <p class="info">
        {{ $t('onboarding.organisation_created_popup.label_info') }}
      </p>
      <div class="action">
        <img
          src="https://media.asq.global/gallery/assets/common/city_bg.png?tr=w-368,h-267"
          alt="City background"
          loading="lazy"
        />
        <WMButton
          class="continue"
          icon-class-name="fa-solid fa-arrow-right fa-lg"
          @click="$emit('create')"
        >
          <span style="margin-left: 5px">{{
            $t('onboarding.organisation_created_popup.button_label_primary')
          }}</span>
        </WMButton>
        <SkipLinks
          :label="
            $t(
              'onboarding.organisation_created_popup.label_skip_link'
            )
          "
          :link-label="
            $t(
              'onboarding.organisation_created_popup.label_skip_link_body'
            )
          "
          :link="'/'"
        />
      </div>
    </div>
  </ModalPopup>
</template>
<script>
import ModalPopup from '@/shared/components/ModalPopup.vue';
import SkipLinks from '@/shared/components/SkipLinks.vue';

export default {
  components: {
    ModalPopup,
    SkipLinks
  }
};
</script>
<style lang="scss" scoped>
@use 'src/shared/scss/base/mixins';

.modal-result-popup {
  .action {
    display: flex;
    flex-direction: column;
  }
}

.modal-popup ::v-deep {
  .modal {
    padding: 65px 30px 20px 30px;
  }
}

h1 {
  text-align: center;
  @include mixins.font-28px-38lh-Black;
}
</style>
