<template>
  <div :class="{ error: errorMessage, inline }" class="form-tel-input">
    <span v-if="label" class="label">
      {{ label }}
      <span v-if="required" class="required">&nbsp;*</span>
    </span>
    <div class="tel-input-wrapper">
      <VueTelInput
        v-model="phoneNumber"
        class="tel-input-text"
        input-classes="tel-input"
        :placeholder="placeholder"
        :dropdown-options="{ disabledDialCode: false }"
        :default-country="regionCode"
        :enabled-country-code="true"
        :enabled-flags="true"
        :disabled-fetching-country="true"
        :disabled="disabled"
        :autofocus="autofocused"
        @onInput="onInput"
      />
      <span v-if="append" class="tel-input-append">
        {{ append }}
      </span>
    </div>
    <div v-if="errorMessage" class="error-message">
      {{ errorMessage }}
    </div>
    <PhoneValidator
      v-if="hasPhoneToBeValidated"
      :phone="phoneToValidate"
      @validated="phoneValidated"
    />
  </div>
</template>

<script lang="ts">
import {
  defineComponent,
  ref,
  computed,
  watch,
  PropType,
  SetupContext
} from '@vue/composition-api';
import PhoneValidator from '@/uikit/PhoneNumber/PhoneValidator.vue';
import VueTelInput from '@/uikit/PhoneNumber/TelephoneField.vue';
import { Translation } from '@/typings/general';

// We are using version 4.0.0
// https://github.com/iamstevendao/vue-tel-input/releases/tag/v4.0.0
// After importing the component to the project, we already saved 400KB in chunk-vendors.[hash].js
// Do we still need this? "@types/vue-tel-input": "^2.1.1",
export default defineComponent({
  components: {
    VueTelInput,
    PhoneValidator
  },
  props: {
    value: {
      type: [Object, String],
      default: () => {}
    },
    required: {
      type: Boolean,
      default: false
    },
    placeholder: {
      type: [String, Object] as PropType<Translation>,
      default: 'Phone number'
    },
    label: {
      type: [String, Object] as PropType<Translation>,
      default: ''
    },
    error: {
      type: [String, Object],
      default: ''
    },
    disabled: {
      type: Boolean,
      default: false
    },
    inline: {
      type: Boolean,
      default: false
    },
    append: {
      type: [String, Object] as PropType<Translation>,
      default: ''
    },
    validate: {
      type: Boolean,
      default: false
    },
    mobile: {
      type: Boolean,
      default: false
    },
    autofocused: {
      type: Boolean,
      default: false
    }
  },
  setup(props: any, context: SetupContext) {
    const { root, emit } = context;
    const phoneNumber = ref<string>('');
    const regionCode = ref<string>('NL');

    const phoneToValidate = ref<object>({});

    const hasPhoneToBeValidated = ref<boolean>(false);

    const error = ref<string>('');
    const errorMessage = computed(() =>
      props.error ? props.error : error.value
    );

    const phoneData = (): Object => {
      return {
        formatted_number: phoneNumber.value,
        region_code: regionCode.value,
        phone_usage_type: props.mobile ? 'LOGIN' : 'GENERAL'
      };
    };

    const onInput = (phone): void => {
      phoneNumber.value = phone?.number.e164;
      regionCode.value = phone?.regionCode;

      emit('input', phoneData());
    };

    const phoneValidated = (isPhoneValid: boolean): void => {
      error.value = isPhoneValid
        ? ''
        : root.$i18n.t('common.errors.phone.validation') as string;
      emit('validated', isPhoneValid);
    };

    watch(
      () => props.value,
      () => {
        if (typeof props.value === 'string') {
          root.$nextTick(() => {
            phoneNumber.value = props.value;
          });
        } else if (typeof props.value === 'object') {
          phoneNumber.value = props.value.formatted_number;
          if (props.value.region_code) {
            regionCode.value = props.value.region_code;
          }
        }

        error.value = '';
      },
      { immediate: true }
    );

    watch(
      () => props.validate,
      () => {
        if (props.validate) {
          phoneToValidate.value = phoneData();
        }
        hasPhoneToBeValidated.value = props.validate;
      },
      { immediate: true }
    );

    return {
      phoneNumber,
      regionCode,
      phoneToValidate,
      hasPhoneToBeValidated,
      errorMessage,
      onInput,
      phoneValidated
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';
.inline ::v-deep {
  .dropdown {
    padding-left: 0 !important;
    .selection {
      margin-left: -4px;
    }
  }
}
.form-tel-input {
  .label {
    display: block;
    color: var.$dark-3;
    margin: 12px 0 12px 0;
    @include mixins.font-14px-20lh-Regular;
  }

  .required {
    color: var.$red-1;
  }

  &.inline {
    &.error {
      .vue-tel-input {
        border-left: none;
        border-right: none;
        border-top: none;
        border-bottom: 2px solid var.$red-1;
      }
    }
    .vue-tel-input {
      border-bottom: 2px solid var.$gray-border;
      border-left: none;
      border-right: none;
      border-top: none;
      border-radius: 0;
      &:focus-within {
        border-bottom: 2px solid var.$dark-1;
      }
    }
  }
}
.tel-input-wrapper {
  height: 52px;
  position: relative;
  display: flex;
  align-items: center;
  justify-content: flex-end;
  .tel-input-text {
    height: 100%;
    width: 100%;
  }
  .tel-input-append {
    height: 20px;
    min-width: 55px;
    padding: 0 5px;
    background-color: var.$dark-3;
    color: var.$white;
    text-align: center;
    position: absolute;
    border-radius: 4px;
    @include mixins.font-12px-16lh-Regular;
    line-height: 20px;
    right: 16px;

    @media #{var.$small-s} {
      bottom: calc(100% + 10px) !important;
      right: 0 !important;
    }
  }
}
.form-tel-input.error ::v-deep {
  .vue-tel-input {
    border: 2px solid var.$red-1;
  }
}
.vue-tel-input {
  border: 2px solid var.$gray-border;
  box-shadow: none !important;
  &.disabled {
    background-color: var.$gray-bg;
    cursor: not-allowed;
  }
}
.vue-tel-input ::v-deep .tel-input {
  margin-top: 1px;
  border-left: 2px solid var.$gray-border;
  padding-left: 16px;
}
.vue-tel-input ::v-deep .selection {
  font-size: 18px;
  line-height: 24px;
}
.vue-tel-input {
  &:focus-within {
    border: 2px solid var.$dark-1;
  }
}
.vue-tel-input.disabled {
  &:focus-within {
    border: 2px solid var.$gray-border;
  }
}
.vue-tel-input.disabled ::v-deep input {
  background-color: var.$gray-bg;
}
.vue-tel-input.disabled ::v-deep .dropdown:hover {
  background-color: var.$gray-bg;
}
.error-message {
  color: var.$red-1;
  margin-top: 8px;
  @include mixins.font-12px-16lh-Regular;
}
</style>
