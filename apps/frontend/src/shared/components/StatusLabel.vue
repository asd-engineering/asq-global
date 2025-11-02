<template>
  <div :class="['status-label', status]">
    {{ $t(`common.${page.toLowerCase()}`) }}
    {{ $t(`common.activation_status.${status}`) }}
  </div>
</template>
<script>
export default {
  props: {
    status: {
      type: String,
      default: 'active',
      validator: val => val === 'active' || val === 'inactive'
    },
    page: {
      type: String,
      default: 'venue',
      validator: val => val === 'space' || val === 'venue'
    }
  }
};
</script>
<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.status-label {
  position: absolute;
  top: 61px;
  left: 0;
  display: flex;
  flex-direction: column;
  justify-content: center;
  width: 100%;
  letter-spacing: 0.6px;
  text-transform: uppercase;
  height: 38px;
  text-align: center;
  font-weight: bold;
  font-size: 12px;
  line-height: 18px;

  &.active {
    background: var.$green-3;
  }

  &.inactive {
    background: var.$dark-5;
  }
}
</style>
