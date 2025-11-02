<template>
  <div class="bottom-toaster">
    <span class="bottom-toaster-label">{{ label }}</span>
    <span class="bottom-toaster-close-icon" @click="onClose">&#x2715;</span>
  </div>
</template>
<script>
export default {
  props: {
    label: {
      type: String,
      default: ''
    },
    onClose: {
      type: Function,
      default: () => {}
    }
  }
};
</script>
<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.bottom-toaster {
  display: flex;
  padding: 17px 24px 15px 28px;
  justify-content: space-between;
  align-items: center;
  margin: 0 40px 0;
  width: calc(100% - 80px);
  background-color: var.$blue-1;
  border-radius: 4px;
  box-shadow: 0 4px 18px rgba(0, 159, 227, 0.2);
  color: var.$white;

  &-close-icon {
    font-size: 20px;
    cursor: pointer;
  }

  &-label {
    @include mixins.font-18px-24lh-Regular;
  }
}
</style>
