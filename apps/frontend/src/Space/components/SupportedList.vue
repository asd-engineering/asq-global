<template>
  <div class="list-item">
    <div class="label">
      <div class="row">
        <div class="list-item__image">
          <i :class="`icon-config_${item[modelPropName].toLowerCase()}`" />
        </div>

        <div class="list-item__content">
          <span class="label-text">
            <span class="label-text-title">{{
              $t(`filter.${type}.${item[modelPropName].toLowerCase()}.title`)
            }}</span>
            <span class="label-text-description">{{
              $t(
                `filter.${type}.${item[
                  modelPropName
                ].toLowerCase()}.description`
              )
            }}</span>
          </span>
          <WMButton
            :key="selected"
            small
            :color="selected ? 'primary' : 'accent'"
            :clear="!selected"
            class="content-action"
            :icon-class-name="`${selected ? '' : 'fa-solid fa-plus fa-xs'}`"
            @click="$emit('click', item)"
          >
            <span :style="`${selected ? '' : 'margin-left: 5px'}`">
              {{
                selected
                  ? $t('customer.space.configurations.added')
                  : $tc(
                      'customer.space.configurations.select',
                      item.configuration_price.toFixed(2)
                    )
              }}
            </span>
          </WMButton>
        </div>
      </div>
      <div v-if="type === 'configurations'" class="row extra-info">
        <i class="fa-solid fa-person-half-dress fa-lg" />
        <span style="margin-left: 5px">{{
          $tc('customer.space.configurations.max_attendees', item.max_guests)
        }}</span>
      </div>
    </div>
  </div>
</template>
<script lang="ts">
import { defineComponent } from '@vue/composition-api';

export default defineComponent({
  name: 'SupportedList',
  props: {
    item: {
      type: Object as () => any,
      default: () => {}
    },
    type: {
      type: String,
      default: ''
    },
    modelPropName: {
      type: String,
      default: ''
    },
    selected: {
      type: Boolean,
      default: false
    }
  }
});
</script>
<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.list-item {
  display: flex;
  width: 100%;
  padding-top: 24px;
  padding-bottom: 12px;
  align-items: flex-start;

  .label {
    flex-grow: 1;
    @include mixins.font-18px-24lh-Medium;
    @include mixins.flex-column-start;

    .row {
      display: flex;
      width: 100%;
      align-items: center;

      .list-item__image {
        width: 100px;
        height: 74px;
        flex-shrink: 0;
        [class^='icon-'] {
          font-size: 5em;
          margin-left: 10px;
        }
      }
      .list-item__content {
        @include mixins.flex-start;
        margin-left: 16px;
        width: 100%;
        .label-text {
          @include mixins.flex-column-start;
          @include mixins.font-18px-24lh-Regular;
          text-align: left;
          min-height: 74px;
          &-description {
            margin-top: 7px;
            @include mixins.font-14px-20lh-Regular;
            @media #{var.$small} {
              @include mixins.font-16px-22lh-Regular;
            }
          }
        }
        .content-action {
          @include mixins.flex-center;
          margin-left: auto;
          width: 100px;
        }
        @media #{var.$small} {
          @include mixins.flex-column-start-between;
          .content-action {
            margin: 8px 0;
          }
        }
      }
    }
  }
  .extra-info {
    @include mixins.font-16px-22lh-Regular;
    color: var.$dark-3;
    padding-left: 116px;
    margin: 8px 0;
  }
}
</style>
