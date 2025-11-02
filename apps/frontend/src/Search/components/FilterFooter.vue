<template>
  <div :class="['filter-footer', { 'scroll-shadow': shadowMode }]">
    <div class="filter-footer-control">
      <WMButton
        small
        color="danger"
        icon-class-name="fa-solid fa-xmark fa-sm"
        @click="$emit('cancel')"
      >
        <span style="margin-left: 5px">{{ $t('common.close') }}</span>
      </WMButton>
      <WMButton
        v-if="hasResetButton"
        small
        ghost
        color="danger"
        class="button-reset-filter"
        icon-class-name="fa-solid fa-repeat fa-sm"
        @click="$emit('reset')"
      >
        <span style="margin-left: 5px">{{ $t('common.reset') }}</span>
      </WMButton>
      <WMButton
        v-if="hasApplyButton"
        small
        icon-class-name="fa-solid fa-check fa-sm"
        @click="$emit('submit')"
      >
        <span style="margin-left: 5px">{{ $t('common.apply') }}</span>
      </WMButton>
    </div>
  </div>
</template>

<script lang="ts">
import { defineComponent, ref, watch } from '@vue/composition-api';

export default defineComponent({
  props: {
    hasApplyButton: {
      type: Boolean,
      default: true
    },
    hasResetButton: {
      type: Boolean,
      default: true
    },
    scrollStatus: {
      type: Boolean,
      default: false
    }
  },
  setup(props) {
    const shadowMode = ref(props.scrollStatus);

    watch(
      () => props.scrollStatus,
      (curr, prev) => {
        if (curr !== prev) {
          shadowMode.value = curr;
        }
      },
      { immediate: true }
    );

    return { shadowMode };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.filter-footer {
  @include mixins.search-filter-info;

  &-control {
    @include mixins.flex-center;
    width: 100%;

    button.primary {
      margin-left: 20px;
    }

    .button-reset-filter {
      margin-left: 20px;
    }
  }
}
.scroll-shadow {
  box-shadow: 0 -6px 24px -2px rgba(#000000, 0.2);
  transition: box-shadow 0.3s linear;
}
</style>
