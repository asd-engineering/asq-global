<template>
  <div class="service-list">
    <span :class="['section-title', { blue: coloredTitle }]">{{ title }}</span>
    <span v-if="!!subTitle" class="section-subtitle">{{ subTitle }}</span>

    <div class="service-list-items">
      <div
        v-for="(key, index) in list"
        :key="`${index}${key}`"
        class="service-item"
      >
        <div class="service-item__content">
          <i
            class="service-item__content__icon"
            :class="[
              `fa-solid fa-${$t(
                `filter.${type}.${key[modelPropName]}.icon`
              )} fa-xs`
            ]"
          />
          <span class="service-item__content__text">
            {{ $t(`filter.${type}.${key[modelPropName]}.title`) }}
          </span>
        </div>
      </div>
    </div>
  </div>
</template>

<script lang="ts">
import { defineComponent, PropType } from '@vue/composition-api';
import { Translation } from '@/typings/general';

export default defineComponent({
  props: {
    modelPropName: {
      type: String,
      default: ''
    },
    list: {
      type: Array,
      default: () => []
    },
    type: {
      type: String,
      default: ''
    },
    title: {
      type: [String, Object] as PropType<Translation>,
      default: ''
    },
    subTitle: {
      type: String,
      default: ''
    },
    coloredTitle: {
      type: Boolean,
      default: false
    }
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.service-list {
  @include mixins.flex-column-stretch-start;
  margin: 0 0 40px;
  border: none;

  .section-title,
  .section-subtitle {
    @include mixins.flex-column-center;
    margin: 0 0 20px;
    border: none;
    width: 100%;

    @include mixins.font-20px-26lh-Regular;
    color: var.$dark-1;

    @include mixins.padding-10-8;

    @media #{var.$small} {
      margin: 0 0 10px;
      @include mixins.font-18px-24lh-Regular;
    }

    @media #{var.$small-s} {
      justify-content: center;
    }
  }

  .blue {
    color: var.$blue-2;
  }

  .section-subtitle {
    @include mixins.font-14px-20lh-Regular;
    color: var.$dark-3;
  }
  .service-list-items {
    @include mixins.flex-center;
    flex-wrap: wrap;
    margin: 0;
    border: none;
    padding: 0;
    width: 100%;
    row-gap: 15px;

    .service-item {
      flex: 0 0 auto;
      @include mixins.flex-column-stretch;
      width: 12%;
      height: 80px;
      border: 2px solid var.$gray-border;
      border-radius: 10px;
      margin-right: 10px;
      box-shadow: var.$shadow-dark-6;

      @include mixins.padding-10-8;

      @media #{var.$medium} {
        width: 15%;
        margin-bottom: 10px;
      }

      @media #{var.$small} {
        width: 45%;
        margin-bottom: 10px;
      }

      &__content {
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
          @include mixins.font-14px-20lh-Regular;
          color: var.$dark-1;
        }
      }
    }
  }
}
</style>
