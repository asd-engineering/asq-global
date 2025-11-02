<template>
  <div class="service-item__content">
    <i
      v-if="$t(`filter.${type}.${item[modelPropName]}.icon`)"
      class="service-item__content__icon"
      :class="[
        `fa-solid fa-${$t(`filter.${type}.${item[modelPropName]}.icon`)} fa-xs`
      ]"
    />
    <div class="service-item__content__text">
      <span>
        {{ $t(`filter.${type}.${item[modelPropName]}.title`) }}
        <QuestionPopover
          v-if="$te(`filter.${type}.${item[modelPropName]}.description`)"
          :styles="'margin: 5px 5px 0'"
          :description="
            $t(`filter.${type}.${item[modelPropName]}.description`)
          "
        />
      </span>
    </div>
  </div>
</template>

<script lang="ts">
import QuestionPopover from '@/uikit/QuestionPopover.vue';
import { defineComponent } from '@vue/composition-api';

export default defineComponent({
  name: 'ServiceList',
  components: {
    QuestionPopover
  },
  props: {
    item: {
      type: Object,
      default: () => {}
    },
    type: {
      type: String,
      default: ''
    },
    modelPropName: {
      type: String,
      default: ''
    }
  }
});
</script>
<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.service-item__content {
  @include mixins.flex-column-center;
  margin: 0;
  border: none;
  padding: 5px 5px 0 0;
  width: 100%;
  height: 100%;
  position: relative;
  text-align: center;

  &__icon {
    font-size: 42px;
    position: absolute;
    z-index: -1;
    color: var.$blue-4;
  }

  &__text {
    display: contents;
    @include mixins.font-14px-20lh-Regular;
    color: var.$dark-1;
    text-shadow: 1px 1px 2px rgba(0, 0, 0, 0.2);
  }
}
</style>
