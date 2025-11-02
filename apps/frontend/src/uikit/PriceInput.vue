<template>
  <div class="form-input inline">
    <label>
      <span v-if="required" class="required floating">*</span>
      <div v-if="label" class="label">
        <span>{{ label }}</span>
        <slot name="label" />
      </div>
      <div :class="['inputs', { 'full-price': withVat }]">
        <div class="input-group">
          <currency-input
            :value="value"
            :placeholder="!!placeholder ? placeholder : placeholder | currency"
            :class="['price', { error: error }]"
            locale="nl"
            @focus="onFocus"
            @input="onChange"
          />
          <span ref="appendBlock" class="append">
            {{ $tc('services.price_input.asking_price_label', vatRate) }}
          </span>
        </div>
        <div class="service-fee">
          <span class="middle-input-info">+ {{ serviceFee }} % = </span>
          <span ref="appendBlock" class="append service">
            {{ $t('services.price_input.service_fee_label') }}
          </span>
        </div>
        <div class="input-group">
          <currency-input
            :value="advertisedPrice"
            :placeholder="computedPlaceholder"
            :class="['advertised', { error: error }]"
            locale="nl"
            @focus="onFocus"
            @input="onChangeAdvertised"
          />
          <span ref="appendBlock" class="append">
            {{ $tc('services.price_input.advertised_price_label', vatRate) }}
          </span>
        </div>
        <div v-if="withVat" class="service-fee">
          <span class="middle-input-info">+ {{ vatRate }} = </span>
          <span ref="appendBlock" class="append service">
            {{ $t('common.vat') }}
          </span>
        </div>
        <div v-if="withVat" class="input-group">
          <currency-input
            :value="finalPrice"
            :placeholder="computedPlaceholderFinalPrice"
            :class="['final', { error: error }]"
            locale="nl"
            @focus="onFocus"
            @input="onChangeFinal"
          />
          <span ref="appendBlock" class="append">
            {{ $tc('services.price_input.final_price_label', vatRate) }}
          </span>
        </div>
      </div>
    </label>
    <div v-if="error" class="error-message">
      {{ error }}
    </div>
  </div>
</template>

<script lang="ts">
import { useOrganisationServiceFeeQuery } from '@/generated-types/graphql.types';
import { withAuthQueryHook } from '@/util/hooks';
import {
  computed,
  defineComponent,
  onMounted,
  ref,
  watch,
  PropType
} from '@vue/composition-api';
import {
  debounce,
  calculatePriceWithTax,
  calculatePriceWithTaxAndVAT
} from '@/util/utils';
import { currencyFilter } from '@/util/templateFilters';
import i18n from '@/i18n/i18n-setup';
import { Undefined, Nullable } from '@/typings/global';
import { Translation } from '@/typings/general';

const useServiceFee = withAuthQueryHook(useOrganisationServiceFeeQuery);
enum INPUT_TYPE {
  PRICE = 'price',
  ADVERTISED = 'advertised',
  FINAL = 'final'
}

const generateAdvertisedPriceAppend = (
  value: number,
  serviceFee: number
): string => {
  return i18n.t(
    'space.facilities.input_placeholder_on_demand_facility_append',
    {
      percent: serviceFee,
      price: calculatePriceWithTax(Number(value || 0), serviceFee)
    }
  ) as string;
};

export default defineComponent({
  name: 'PriceInput',
  props: {
    value: {
      type: [String, Number],
      default: ''
    },
    error: {
      type: [String, Boolean],
      default: ''
    },
    max: {
      type: Number,
      default: 99999
    },
    advertised: {
      type: Boolean,
      default: false
    },
    placeholder: {
      type: [String, Number],
      default: 0
    },
    label: {
      type: [String, Object] as PropType<Translation>,
      default: ''
    },
    required: {
      type: Boolean,
      default: false
    },
    vat: {
      type: Number,
      default: null
    },
    service: {
      type: Boolean,
      default: false
    },
    withServiceFee: {
      type: Boolean,
      default: false
    },
    withVat: {
      type: Boolean,
      default: false
    }
  },
  setup(props, { emit }) {
    const { result } = useServiceFee(
      {},
      {
        clientId: 'legacy'
      }
    );
    const advertisedPrice = ref<Nullable<number>>(null);
    const finalPrice = ref<Nullable<number>>(null);
    const targetInput = ref<string>('');
    const serviceFee = computed<Undefined<Nullable<number>>>(
      () => result?.value?.viewerApiKey?.getApiOrganisation?.serviceFee
    );
    const VAT = computed<Undefined<Nullable<number>>>(
      () => result?.value?.viewerApiKey?.getApiOrganisation?.vatRate
    );

    const vatRate = computed<string>(() => {
      if (!props.service) {
        return `${VAT.value}% `;
      } else {
        return props.vat ? `${props.vat}% ` : '';
      }
    });

    const append = computed(() =>
      generateAdvertisedPriceAppend(props.value || 0, serviceFee.value)
    );

    const updateAdvertised = debounce(() => {
      advertisedPrice.value =
        Number(calculatePriceWithTax(props.value, serviceFee.value)) || null;
    }, 500);

    const updateFinal = debounce(() => {
      finalPrice.value =
        Number(
          calculatePriceWithTaxAndVAT(props.value, serviceFee.value, VAT.value)
        ) || null;
    }, 500);

    onMounted(() => {
      updateAdvertised();
      updateFinal();
    });
    const onChange = (event): void => {
      emit('input', event);
      if (targetInput.value === INPUT_TYPE.PRICE) {
        updateAdvertised();
        updateFinal();
      }
    };
    const onFocus = (event): void => {
      const firstClassName = event.target.className.substr(
        0,
        event.target.className.indexOf(' ')
      );
      targetInput.value = firstClassName || event.target.className;
    };
    const onChangeAdvertised = debounce(event => {
      if (targetInput.value === INPUT_TYPE.ADVERTISED) {
        const price = Number((event * 100) / ((serviceFee.value || 0) + 100));
        emit('input', price);
      }
    }, 500);

    const onChangeFinal = debounce(event => {
      if (targetInput.value === INPUT_TYPE.FINAL) {
        const price = Number(
          event /
            ((VAT.value || 0) / 100 + 1) /
            ((serviceFee.value || 0) / 100 + 1)
        );
        emit('input', price);
      }
    }, 500);

    watch(
      () => props.value,
      () => {
        updateAdvertised();
        updateFinal();
        if (!props.value) {
          advertisedPrice.value = null;
          finalPrice.value = null;
        }
      },
      { immediate: true }
    );

    const computedPlaceholder = computed(() => {
      if (typeof props.placeholder === 'string') return props.placeholder;
      if (props.withServiceFee)
        return currencyFilter(
          props.placeholder * (1 + Number(serviceFee.value) / 100)
        );
      return currencyFilter(props.placeholder);
    });

    const computedPlaceholderFinalPrice = computed(() => {
      if (typeof props.placeholder === 'string') return props.placeholder;
      if (props.withVat)
        return currencyFilter(
          props.placeholder *
            (1 + Number(serviceFee.value) / 100) *
            (1 + Number(VAT.value) / 100)
        );
      return currencyFilter(props.placeholder);
    });

    return {
      append,
      advertisedPrice,
      computedPlaceholder,
      computedPlaceholderFinalPrice,
      finalPrice,
      onChangeAdvertised,
      onChangeFinal,
      serviceFee,
      vatRate,
      onChange,
      onFocus
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.form-input {
  width: 100%;
  position: relative;

  .inputs {
    display: flex;
    margin-bottom: 15px;
    &.full-price {
      margin-bottom: 28px;
      @media (max-width: 1280px) {
        flex-direction: column;
      }
      @media #{var.$small} {
        flex-direction: row;
      }
      @media (max-width: 680px) {
        flex-direction: column;
      }
    }
  }

  .required {
    color: var.$red-1;
    position: absolute;
    left: -16px;
    z-index: 1;
  }
  .label {
    color: var.$dark-2;
    margin-bottom: 4px;
    @include mixins.font-16px-22lh-Medium;

    .required {
      position: absolute;
      left: -16px;
    }
  }

  .input-group {
    display: flex;
    flex: 1;
    align-items: center;
    position: relative;
    margin-bottom: 35px;
    .prepend {
      color: var.$dark-3;
      position: absolute;
      padding-bottom: 2px;
      @include mixins.font-18px-24lh-Regular;
    }

    input {
      border-bottom: 2px solid var.$gray-border;
      border-left: none;
      border-right: none;
      border-top: none;
      padding-left: 0;
      width: 100%;
      height: 52px;
      box-sizing: border-box;
      border-radius: 4px;
      @include mixins.font-18px-24lh-Regular;

      &:focus {
        border-bottom: 2px solid var.$dark-1;
        border-left: none;
        border-right: none;
        border-top: none;
      }

      &.error {
        border-left: none;
        border-right: none;
        border-top: none;
        border-bottom: 2px solid var.$red-1;
      }

      &::placeholder {
        color: var.$dark-3;
      }
    }
  }
  .middle-input-info {
    height: 20px;
    width: 55px;
    background-color: var.$dark-3;
    color: var.$white;
    text-align: center;
    border-radius: 4px;
    @include mixins.font-12px-16lh-Regular;
    line-height: 20px;
    margin: 20px 15px;

    @media (max-width: 1280px) {
      margin: 20px 10px 10px;
    }
  }
  .error-message {
    color: var.$red-1;
    margin-top: 8px;
    @include mixins.font-12px-16lh-Regular;
  }
  .append {
    height: 20px;
    width: auto;
    position: absolute;
    bottom: -24px;
    left: -10px;
    color: var.$dark-3 !important;
    padding: 0 10px;
    text-align: center;
    border-radius: 4px;
    @include mixins.font-14px-20lh-Italic;
    line-height: 20px;
    &.service {
      left: 50%;
      transform: translateX(-50%);
      white-space: nowrap;
    }
  }
  .service-fee {
    display: flex;
    justify-content: center;
    min-width: 125px;
    margin-bottom: 35px;
    position: relative;
    @media (max-width: 1280px) {
      margin-bottom: 30px;
    }
  }
  .error-message {
    margin-bottom: 15px;
  }
}
</style>
