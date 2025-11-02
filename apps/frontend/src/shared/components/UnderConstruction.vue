<template>
  <ModalPopup @close="$emit('close')">
    <h1>Sorry, this feature is unavailable yet!</h1>
    <div class="modal-result-popup">
      <p class="info">Please contact developers for more details</p>
      <div class="action">
        <img
          src="https://media.asq.global/gallery/assets/common/under_construction_m5HeUUKP0.png"
          alt="Under construction"
        />
      </div>
    </div>
  </ModalPopup>
</template>
<script>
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
  }
}

h1 {
  text-align: center;
  @include mixins.font-28px-38lh-Black;
}
</style>
