<template>
  <div class="facility-item" :class="{ borderless: itemForm.fields }">
    <div v-if="itemForm.selectable" class="checkbox-item">
      <FormCheckbox
        :id="`check-${itemForm.label}`"
        v-model="itemForm.selected"
        :label="$t(`${locales}.${itemForm.label}.title`)"
        :popover="
          $te(`${locales}.${itemForm.label}.description`)
            ? $t(`${locales}.${itemForm.label}.description`)
            : ''
        "
        :icon-classes="[
          `fa-solid fa-${$t(`${locales}.${itemForm.label}.icon`)} fa-xs`
        ]"
        class="item-checkbox"
        @input="$emit('onInput', itemForm.selected, itemForm.id)"
      />
      <transition name="toggle-appear">
        <Toggle
          v-if="demandToggle && itemForm.selected"
          v-model="itemForm.onDemand"
          :class="['facility-toggle', { default: !itemForm.allowOnDemand }]"
        >
          <Option
            :label="
              $t(
                'components.space_configurations_selector.default_switcher.default'
              )
            "
            :value="false"
          />
          <Option
            v-if="itemForm.allowOnDemand"
            :label="
              $t(
                'components.space_configurations_selector.default_switcher.on_request'
              )
            "
            :value="true"
          />
        </Toggle>
      </transition>
    </div>
    <div v-if="!itemForm.selectable" class="non-selectable">
      <div class="icon">
        <i :class="[`fa-solid fa-${itemForm.icon} fa-xs`]" />
      </div>
      <div class="label">
        {{ itemForm.label }}
      </div>
    </div>
    <div v-if="itemForm.fields" class="items-form">
      <WMInput
        v-for="(field, index) in itemForm.fields"
        :key="index"
        v-model="field.value"
        :placeholder="field.placeholder"
        :inline="true"
        :required="field.required"
      />
    </div>
    <slot />
  </div>
</template>

<script lang="ts">
import { defineComponent, computed } from '@vue/composition-api';
import FormCheckbox from '@/shared/components/form/FormCheckbox.vue';
import Toggle, { Option } from '@/uikit/Toggle.vue';

export default defineComponent({
  components: {
    Option,
    Toggle,
    FormCheckbox
  },
  props: {
    demandToggle: {
      type: Boolean,
      default: false
    },
    item: {
      type: Object,
      default: () => {}
    },
    locales: {
      type: String,
      default: ''
    }
  },
  setup(props) {
    return {
      itemForm: computed(() => props.item)
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.facility-item {
  display: flex;
  flex-direction: column;
  position: relative;
  &.borderless {
    border-bottom: var.$border-1-gray;
    .non-selectable {
      border-bottom: none;
    }
  }
  .facility-toggle {
    width: 280px;
    margin-top: 4px;
    &.default {
      width: 140px;
    }
  }
  .checkbox-item {
    border-bottom: var.$border-1-gray;
    padding: 14px 0;
    .form-checkbox ::v-deep {
      .label {
        @include mixins.font-18px-24lh-Medium;
      }
    }
  }
  .non-selectable {
    display: flex;
    align-items: center;
    justify-content: flex-start;
    padding: 16px 0;
    border-bottom: var.$border-1-gray;
    @include mixins.font-18px-24lh-Medium;

    .icon {
      margin-right: 13px;
    }
  }
  .items-form {
    display: flex;
    margin-bottom: 23px;

    .form-input {
      margin-right: 32px;

      &:last-child {
        margin-right: 0;
      }
    }
  }
  .toggle-appear {
    &-enter,
    &-leave-to {
      max-height: 0;
      opacity: 0;
    }
    &-enter-to,
    &-leave {
      max-height: 29px;
      opacity: 1;
    }
    &-enter-active,
    &-leave-active {
      transition: all 0.15s ease-in-out;
    }
  }
}
</style>
