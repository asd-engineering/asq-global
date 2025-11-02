<template>
  <ModalPopup
    v-if="value"
    v-scroll-lock="value"
    class="social-location-popup"
    @close="$emit('input', false)"
  >
    <h1 class="social-location-popup-title">
      {{ $t('components.social_location_modal.title') }}
    </h1>
    <div
      class="social-location-popup-description"
      v-html="$t('components.social_location_modal.description')"
    />
    <div v-html="$t('components.social_location_modal.list')"></div>
  </ModalPopup>
</template>

<script lang="ts">
import ModalPopup from '@/shared/components/ModalPopup.vue';
import { defineComponent } from '@vue/composition-api';

export default defineComponent({
  components: { ModalPopup },
  props: {
    value: {
      type: Boolean,
      default: false
    }
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';

.social-location-popup ::v-deep {
  .modal {
    padding: 40px 40px 60px !important;
    width: 60%;
    max-width: 900px;
  }

  @media #{var.$small} {
    .modal {
      width: 90%;
      padding: 40px 25px !important;

      .close ::v-deep {
        right: 15px !important;
      }
    }
  }
  @media #{var.$small-s} {
    .modal {
      width: 98%;
    }
  }
  h1 {
    margin-bottom: 20px !important;
  }
  ul {
    span {
      font-style: italic;
    }
  }
  li {
    padding-left: 20px;
  }
}
</style>
