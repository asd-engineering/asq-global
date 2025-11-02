<template>
  <li class="space-select--option">
    <WMCheckbox
      :value="selected"
      size="small"
      :label="space.name"
      @input="$emit('change', $event)"
    />
  </li>
</template>

<script lang="ts">
import { defineComponent } from '@vue/composition-api';
import { SpaceData } from '@/components/SpaceSelector/types';

export default defineComponent({
  props: {
    space: {
      type: Object as () => SpaceData,
      default: null
    },
    selected: {
      type: Boolean,
      default: null
    }
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.space-select--option {
  &:not(:last-of-type) {
    margin-bottom: 15px;

    ::v-deep {
      .checkbox {
        align-items: flex-start;

        .label-text {
          width: 100%;
          border-bottom: var.$border-1-gray;
          padding-bottom: 10px;
        }
      }
    }
  }

  ::v-deep {
    .checkbox {
      padding: 0;
      align-items: center;

      .label-text-title {
        @include mixins.font-18px-24lh-Medium();
        padding-bottom: 10px;
      }
    }
  }
}
</style>
