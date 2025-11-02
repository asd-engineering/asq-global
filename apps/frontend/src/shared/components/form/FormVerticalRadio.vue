<template>
  <div class="radio form-input">
    <div class="form-label">
      {{ title }}
    </div>
    <div class="radio-option">
      <div class="radio-row" @click="switchOption(0)">
        <div class="radio-left">
          <span class="icon">
            <img
              v-if="selectedOption === 0"
              src="/img/common/radio_checked.svg"
              alt="checked"
            />
            <img v-else src="/img/common/radio_unchecked.svg" alt="unchecked" />
          </span>
          <div :class="{ 'radio-label': true, 'no-border': labelDescription }">
            {{ firstLabel }}
          </div>
        </div>
      </div>
      <div v-if="firstLabelDescription" class="radio-description">
        {{ firstLabelDescription }}
      </div>
    </div>
    <div v-if="secondLabel" class="radio-option">
      <div class="radio-row" @click="switchOption(1)">
        <div class="radio-left">
          <span class="icon">
            <img
              v-if="selectedOption === 1"
              src="/img/common/radio_checked.svg"
              alt="checked"
            />
            <img v-else src="/img/common/radio_unchecked.svg" alt="unchecked" />
          </span>
          <div
            :class="{
              'radio-label': true,
              'no-border': labelDescription
            }"
          >
            {{ secondLabel }}
          </div>
        </div>
        <div class="radio-right" />
      </div>
      <div v-if="secondLabelDescription" class="radio-description">
        {{ secondLabelDescription }}
      </div>
      <div v-if="selectedOption === 1" class="radio-input">
        <FormIncrementedInput
          v-if="hasIncrementedInput"
          :value="form[limit]"
          :min-value="1"
          input-number-min-zero
          :max-value="
            ['max_inventory', 'maxInventory'].includes(limit) ? 999 : undefined
          "
          :items-name="limitPlaceholder"
          :placeholder="
            $t('space.details.value_bookings_number_unlimited')
          "
          @input="$emit('updatedLimit', $event)"
        />
      </div>
    </div>
    <div v-if="thirdLabel" class="radio-option">
      <div class="radio-row" @click="switchOption(2)">
        <div class="radio-left">
          <span class="icon">
            <img
              v-if="selectedOption === 2"
              src="/img/common/radio_checked.svg"
              alt="checked"
            />
            <img v-else src="/img/common/radio_unchecked.svg" alt="unchecked" />
          </span>
          <div :class="{ 'radio-label': true, 'no-border': labelDescription }">
            {{ thirdLabel }}
          </div>
        </div>
      </div>
      <div v-if="thirdLabelDescription" class="radio-description">
        {{ thirdLabelDescription }}
      </div>
    </div>
  </div>
</template>

<script lang="ts">
import { defineComponent, watch, ref, PropType } from '@vue/composition-api';
import FormIncrementedInput from '@/shared/components/form/FormIncrementedInput.vue';
import { Translation } from '@/typings/general';

export default defineComponent({
  components: {
    FormIncrementedInput
  },
  props: {
    value: {
      type: Number,
      default: 0
    },
    title: {
      type: [String, Object] as PropType<Translation>,
      default: ''
    },
    firstLabel: {
      type: [String, Object] as PropType<Translation>,
      default: ''
    },
    firstLabelDescription: {
      type: [String, Object] as PropType<Translation>,
      default: ''
    },
    secondLabel: {
      type: [String, Object] as PropType<Translation>,
      default: ''
    },
    secondLabelDescription: {
      type: [String, Object] as PropType<Translation>,
      default: ''
    },
    thirdLabel: {
      type: [String, Object] as PropType<Translation>,
      default: ''
    },
    thirdLabelDescription: {
      type: [String, Object] as PropType<Translation>,
      default: ''
    },
    limitPlaceholder: {
      type: [String, Object] as PropType<Translation>,
      default: ''
    },
    labelDescription: {
      type: Boolean,
      default: false
    },
    form: {
      type: Object,
      default: () => {}
    },
    limit: {
      type: String,
      default: ''
    },
    hasIncrementedInput: {
      type: Boolean,
      default: false
    }
  },
  setup(props, { emit }) {
    const selectedOption = ref<number>(props.value);

    watch(
      () => props.value,
      () => {
        selectedOption.value = props.value;
        emit('input', selectedOption.value);
      },
      { immediate: true }
    );

    const switchOption = (optionId: number): void => {
      if (!props.secondLabel) return;

      selectedOption.value = optionId;

      if (props.limit !== 'decisionTime') emit('updatedLimit', 0);
      emit('input', selectedOption.value);
    };

    return {
      selectedOption,
      switchOption
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.radio {
  padding: 28px 0 0;
  .form-label {
    margin-bottom: 12px;
  }
  .radio-option {
    margin-bottom: 14px;
    .radio-row {
      cursor: pointer;
      display: flex;
      align-items: center;
      justify-content: space-between;
      margin-bottom: 6px;

      .radio-label {
        flex: 1;
        padding: 12px 0;
        border-bottom: var.$border-2-gray;

        &.no-border {
          border: none;
        }
      }

      .radio-left {
        width: 100%;
        display: flex;
        align-items: center;
        @include mixins.font-18px-24lh-Medium;
        .icon {
          width: 15px;
          margin-right: 12px;
          @include mixins.flex-center;
        }
      }
      .hidden {
        opacity: 0;
      }
    }
    .radio-description {
      color: var.$dark-2;
      margin-left: 28px;
      padding-bottom: 12px;
      border-bottom: none;
      @include mixins.font-16px-22lh-Regular;

      .incremented-input {
        margin-top: 26px;
        margin-bottom: 0;
      }
      .vertical-radio-selector {
        margin-bottom: 14px;
        ::v-deep .ui-select-dropdown {
          z-index: 1;
          padding: 0;
          background: var.$white;

          .ui-select-option {
            border-bottom: var.$border-1-gray;
            padding: 12px 17px;
          }
        }
      }
    }
  }
}
</style>
