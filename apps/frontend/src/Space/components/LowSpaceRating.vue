<template>
  <ModalPopup v-if="!isSeen && isRatingLow" @close="isSeen = true">
    <h1>{{ $t('space.low_rating_modal.title') }}</h1>
    <div class="modal-result-popup">
      <p>{{ $t('space.low_rating_modal.content') }}</p>
      <WMButton
        icon-class-name="fa-solid fa-check fa-sm"
        color="accent"
        @click="isSeen = true"
      >
        <span style="margin-left: 5px">{{
          $t('space.low_rating_modal.button_text')
        }}</span>
      </WMButton>
    </div>
  </ModalPopup>
</template>

<script lang="ts">
import { defineComponent, ref, computed } from '@vue/composition-api';
import ModalPopup from '@/shared/components/ModalPopup.vue';

export default defineComponent({
  components: {
    ModalPopup
  },
  props: {
    organisationRating: {
      type: Number,
      required: true
    }
  },
  setup(props: { organisationRating: number }) {
    const isSeen = ref<boolean>(false);
    const isRatingLow = computed(() => props.organisationRating <= 4);

    return {
      isRatingLow,
      isSeen
    };
  }
});
</script>
<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.modal-popup ::v-deep {
  .modal {
    padding: 28px !important;
  }
}

.modal-result-popup {
  @include mixins.flex-column-center;

  p {
    text-align: center;
  }

  button {
    margin-top: 20px;
  }
}

h1 {
  @include mixins.font-28px-38lh-Black;
}
</style>
