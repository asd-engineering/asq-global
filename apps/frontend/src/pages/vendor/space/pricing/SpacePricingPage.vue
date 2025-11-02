<template>
  <div>
    <PageLoadingBar v-if="$route.params.venueId && !dataLoaded" />
    <div
      v-if="!$route.params.venueId || dataLoaded"
      class="space-pricing space-vendor-block"
    >
      <h1>{{ $t('space.pricing.label_header') }}</h1>
      <form
        v-if="form && loaded"
        v-focusNextOnEnter
        class="space-pricing-form"
        @submit.prevent
      >
        <PriceInput
          id="half_day_price"
          v-model="form.half_day_price"
          data-gtm="space_pricing_form_half_day_price_input"
          :max="50000"
          :label="$t('space.pricing.input_label_half_day_price')"
          :placeholder="0"
          :error="form.errors('half_day_price')"
          advertised
          required
          with-vat
          @input="setHalfDayPrice"
        />
        <PriceInput
          id="day_price"
          v-model="form.day_price"
          data-gtm="space_pricing_form_day_price_input"
          :placeholder="parseFloat(automaticPrices.day || '0')"
          :max="50000"
          class="day-price-input"
          :label="$t('space.pricing.input_label_day_price')"
          :error="form.errors('day_price')"
          advertised
          with-service-fee
          with-vat
          required
        >
          <template #label>
            <div class="popover">
              <Popover :offset="[0, -180]">
                <div class="popover-icon">
                  <i class="fa-solid fa-circle-question fa-sm" />
                </div>
                <div slot="content" class="popover-content">
                  {{ $t('space.pricing.input_price_popover_info') }}
                </div>
              </Popover>
            </div>
          </template>
        </PriceInput>
        <PriceInput
          id="full_day_price"
          v-model="form.full_day_price"
          data-gtm="space_pricing_form_half_full_day_price_input"
          :placeholder="parseFloat(automaticPrices.fullDay || '0')"
          :max="50000"
          :label="$t('space.pricing.input_label_day_evening_price')"
          :error="form.errors('full_day_price')"
          advertised
          with-service-fee
          with-vat
          required
        />
        <div class="info form-input">
          {{ $t('space.pricing.label_info') }}
        </div>
        <div class="radio form-input">
          <div class="form-label">
            {{ $t('space.pricing.input_label_shorter_bookings') }}
          </div>
          <div class="radio-option">
            <div class="radio-row" @click="toggleCustomPrice(false)">
              <div class="radio-left">
                <span class="icon">
                  <img
                    v-if="!form.showCustomPrice"
                    src="/img/common/radio_checked.svg"
                    alt="checked"
                  />
                  <img
                    v-if="form.showCustomPrice"
                    src="/img/common/radio_unchecked.svg"
                    alt="checked"
                  />
                </span>
                <div class="radio-label">
                  {{
                    $t('space.pricing.radio_label_half_day_rate', {
                      price: form.half_day_price
                    })
                  }}
                </div>
              </div>
              <div class="radio-right" />
            </div>
            <div class="radio-description" />
          </div>
          <div class="radio-option">
            <div class="radio-row" @click="toggleCustomPrice(true)">
              <div class="radio-left">
                <span class="icon">
                  <img
                    v-if="form.showCustomPrice"
                    src="/img/common/radio_checked.svg"
                    alt="checked"
                  />
                  <img
                    v-if="!form.showCustomPrice"
                    src="/img/common/radio_unchecked.svg"
                    alt="checked"
                  />
                </span>
                <div class="radio-label">
                  {{ $t('space.pricing.radio_label_custom_price') }}
                </div>
              </div>
              <div class="radio-right" />
            </div>
            <div
              class="radio-description"
              :class="{ inline: form.showCustomPrice }"
            >
              <PriceInput
                v-if="form.showCustomPrice"
                id="short_day_price"
                v-model="form.short_day_price"
                data-gtm="space_pricing_form_custom_price_input"
                :max="50000"
                :placeholder="0"
                :error="form.errors('short_day_price')"
                advertised
                with-vat
                required
              />
            </div>
          </div>
        </div>
        <FormIncrementedInput
          id="service_break"
          v-model="form.service_break"
          data-gtm="space_pricing_form_service_break_input"
          :min-value="0"
          :step="30"
          :max-value="120"
          :max-length="3"
          disabled
          :label="$t('space.pricing.input_label_cleaning_interval')"
          :items-name="
            $t('space.pricing.input_placeholder_cleaning_interval')
          "
          :error="form.errors('service_break')"
        />
        <div class="info form-input">
          {{ $t('space.pricing.label_info_cleaning_interval') }}
        </div>
        <div class="form-input">
          <div class="form-label">
            {{ $t('space.pricing.radio_label_discount') }}
          </div>
          <Toggle v-model="form.has_discount" class="space-pricing__toggle">
            <Option
              :label="$t('space.pricing.radio_label_no')"
              :value="false"
            />
            <Option
              :label="$t('space.pricing.radio_label_yes')"
              :value="true"
            />
          </Toggle>
          <InputWithPostfix
            v-if="form.has_discount"
            id="discount_percentage"
            v-model="form.discount_percentage"
            data-gtm="space_pricing_form_discount_percentage_input"
            :inline="true"
            :type="'number'"
            :append="$t('space.pricing.input_append_discount')"
            :append-class="'service'"
            :max-length="2"
            :error="form.errors('discount_percentage')"
            :postfix="'discount'"
            percentage
            required
          />
          <WMInput
            v-if="form.has_discount"
            id="discount_description"
            v-model="form.discount_description"
            data-gtm="space_pricing_form_discount_description_input"
            :inline="true"
            :placeholder="
              $t(
                'space.pricing.input_placeholder_discount_description'
              )
            "
            :error="form.errors('discount_description')"
            required
          />
          <div v-if="form.has_discount" class="info form-input">
            {{ $t('space.pricing.label_info_discount') }}
          </div>
        </div>
        <br />
        <div class="form-input">
          <div class="form-label">
            {{ $t('space.pricing.label_chart') }}
          </div>
          <br />
          <PricingGraph
            v-if="form.half_day_price && renderChart"
            :chart-options="generateChartOptions()"
            :chart-data="generateChartData()"
            class="chart"
          />
        </div>
        <WMButton
          data-gtm="space_pricing_form_reset_button"
          small
          class="reset"
          color="danger"
          icon-class-name="fa-solid fa-xmark fa-xs"
          style="margin-top: 10px"
          @click="reset"
        >
          <span style="margin-left: 5px">
            {{ $t('space.pricing.button_label_reset') }}
          </span>
        </WMButton>
        <WMButton
          v-if="!$route.params.spaceId"
          data-gtm="space_pricing_form_continue_button"
          straight
          color="primary primary-button"
          :disabled="!canContinue"
          :icon-class-name="`${
            canContinue ? 'fa-solid fa-arrow-right fa-lg' : ''
          }`"
          @click="mainAction"
        >
          <span :style="`${canContinue ? 'margin-left 5px' : ''}`">
            {{
              $t(
                canContinue
                  ? 'space.pricing.button_label_primary'
                  : 'space.pricing.button_label_primary_not_ready'
              )
            }}
          </span>
        </WMButton>
      </form>
    </div>
  </div>
</template>

<script lang="ts">
import {
  defineComponent,
  watch,
  ref,
  computed,
  onMounted,
  getCurrentInstance,
  reactive,
  SetupContext
} from '@vue/composition-api';
import { cloneDeep, isEqual } from 'lodash';
import PricingGraph from '@/pages/vendor/space/pricing/PricingGraph.vue';
import FormIncrementedInput from '@/shared/components/form/FormIncrementedInput.vue';
import PriceInput from '@/uikit/PriceInput.vue';
import PageLoadingBar from '@/shared/components/PageLoadingBar.vue';
import SpacePricingForm from '@/pages/vendor/space/pricing/forms/SpacePricingForm';
import { ROUTE_LIST_NAMES } from '@/config/router/appRoutes';
import toJSON from '@/api/base/toJSON';
import getSpace from '@/api/space/getById';
import Toggle, { Option } from '@/uikit/Toggle.vue';
import InputWithPostfix from '@/components/InputWithPostfix';
import useAsyncPage, {
  UseAsyncPageReturn
} from '@/shared/composables/useAsyncPage';
import Popover from '@/components/Popover.vue';

export default defineComponent({
  components: {
    PricingGraph,
    PriceInput,
    FormIncrementedInput,
    PageLoadingBar,
    Popover,
    Toggle,
    Option,
    InputWithPostfix
  },
  directives: {
    focusNextOnEnter: {
      inserted(el, _, vnode) {
        el.addEventListener('keyup', ev => {
          let index = [...vnode.elm.elements].indexOf(ev.target);
          if (ev.code === 'Enter' && index < vnode.elm.length - 1) {
            vnode.elm[index + 2].focus(); // Focus next price input (not advertised)
          }
        });
      }
    }
  },
  props: {
    revert: {
      type: Boolean,
      default: false
    },
    onSave: {
      type: Boolean,
      default: false
    }
  },
  setup(props: any, context: SetupContext) {
    const { root, emit } = context;
    const automaticPrices = reactive({
      day: null,
      fullDay: null
    });
    const errors = ref<any>([]);
    const form = ref<any>({});
    const formLoaded = ref<any>({});
    const instance = getCurrentInstance();
    const labels = [...Array(12).keys()].map(x => `${x + 1}h`);
    const loaded = ref<boolean>(false);
    const renderChart = ref<boolean>(true);
    const saving = ref<boolean>(false);

    watch(
      () => form.value,
      () => {
        if (formLoaded.value && !isEqual(formLoaded.value, form.value)) {
          emit('updateSpaceDetails', {
            data: {
              halfDayPrice: form.value.half_day_price,
              dayPrice: form.value.day_price,
              fullDayPrice: form.value.full_day_price,
              hasDiscount: !!form.value.has_discount,
              shortDayPrice: form.value.showCustomPrice
                ? form.value.short_day_price
                : form.value.half_day_price,
              discountPercentage: form.value.discount_percentage || null,
              discountDescription: form.value.discount_description,
              serviceBreak: form.value.service_break
            }
          });
        } else {
          emit('noChanges');
        }
      },
      { deep: true, immediate: true }
    );

    const spacePricing = computed(
      () => globalThis.$store.getters['$_vendor/spacePricing']
    );

    const datas = computed(() => {
      const prices = [];
      for (let i = 1; i <= 12; i += 1) {
        let price = 0;
        if (form.value.showCustomPrice && form.value.short_day_price && i < 4) {
          price = form.value.short_day_price;
        } else if (
          (form.value.full_day_price &&
            form.value.day_price &&
            i > 4 &&
            i < 8) ||
          (!form.value.full_day_price && form.value.day_price && i > 4)
        ) {
          price =
            (form.value.half_day_price +
              ((form.value.day_price - form.value.half_day_price) / 4) *
                (i - 4)) /
            i;
        } else if (
          (form.value.full_day_price && i > 8) ||
          (!form.value.day_price && form.value.full_day_price && i > 4)
        ) {
          price =
            (form.value.day_price +
              ((form.value.full_day_price - form.value.day_price) / 4) *
                (i - 8)) /
            i;
        } else if (form.value.day_price && i === 8) {
          price = form.value.day_price / 8;
        } else price = form.value.half_day_price / 4;
        let hoursModifier = i;
        if (i <= 4) hoursModifier = 4;
        if (form.value.showCustomPrice && form.value.short_day_price && i < 4) {
          if (
            (form.value.half_day_price / 4) * i >
            form.value.short_day_price
          ) {
            price = form.value.half_day_price / 4;
            hoursModifier = i;
          } else {
            price = form.value.short_day_price;
            hoursModifier = 1;
          }
        }
        prices.push(Math.round(price * hoursModifier));
      }
      return prices;
    });

    const reset = (): void => {
      form.value = new SpacePricingForm();
      automaticPrices.day = null;
      automaticPrices.fullDay = null;
    };

    watch(
      () => props.revert,
      () => {
        if (props.revert) {
          form.value = cloneDeep(formLoaded.value);
        }
      },
      { immediate: true }
    );

    watch(
      () => spacePricing.value,
      value => {
        if (value && !root.$route.params.venueId) {
          form.value.loadFromModel(spacePricing.value);
        }
      },
      { immediate: true }
    );

    watch(
      () => props.onSave,
      () => {
        if (props.onSave) {
          formLoaded.value = cloneDeep(form.value);
        }
      },
      { immediate: true }
    );

    const generateChartData = () => {
      return {
        labels: labels,
        datasets: [
          {
            label: 'Your total earning, €',
            fill: true,
            backgroundColor: 'rgba(215, 243, 255, 0.5)',
            pointStyle: 'circle',
            borderColor: '#009FE3',
            borderWidth: 2,
            data: datas.value
          }
        ]
      };
    };

    const generateChartOptions = () => {
      return {
        responsive: true,
        maintainAspectRatio: false,
        legend: { display: false },
        scales: {
          yAxes: [
            {
              ticks: {
                callback: label => `€${label}`,
                min: 0,
                fontSize: 10
              }
            }
          ],
          xAxes: [
            {
              ticks: {
                fontSize: 10
              }
            }
          ]
        }
      };
    };

    const checkErrors = () => {
      errors.value = [];
      form.value.validate(instance);
      Object.keys(form.value).forEach(key => {
        const err = form.value.errors(key);
        if (err) {
          errors.value.push(key);
        }
      });
      if (errors.value.length) {
        if (
          errors.value[0] === 'short_day_price' &&
          !form.value.showCustomPrice
        ) {
          return [];
        }
        root.$scrollTo(`#${errors.value[0]}`, 1500, { offset: -100 });
      }
      return errors.value;
    };

    const toggleCustomPrice = (value): void => {
      form.value.showCustomPrice = value;

      if (!form.value.showCustomPrice) {
        // When custom price toggle is off, short day price must be set to half day price
        form.value.short_day_price = form.value.half_day_price;
      }
    };

    const canContinue = computed(() => {
      if (saving.value) {
        checkErrors();
        return !errors.value.length;
      }
      return true;
    });

    const { dataLoaded, callAPIAction }: UseAsyncPageReturn = useAsyncPage();

    const setHalfDayPrice = (val): void => {
      const price = val || 0;
      automaticPrices.day = (price * 2).toFixed(2);
      automaticPrices.fullDay = (price * 3).toFixed(2);
    };

    const mainAction = async ev => {
      if (!ev.x && !ev.y) {
        return;
      }
      saving.value = true;
      checkErrors();
      if (!errors.value.length) {
        globalThis.$store.commit('$_vendor/SET_SPACE_PRICING', form.value);
        globalThis.$router.push({
          name: ROUTE_LIST_NAMES.ONBOARDING.SPACE.FEATURES
        });
      }
    };

    watch(
      () => form.value,
      () => {
        if (
          !form.value.half_day_price ||
          !form.value.day_price ||
          !form.value.full_day_price
        )
          return;
        globalThis.$store.commit('$_vendor/SET_SPACE_PRICING', form.value);
      },
      { deep: true, immediate: true }
    );

    onMounted(async () => {
      form.value = new SpacePricingForm();
      const { spaceId } = root.$route.params;
      await callAPIAction('$_vendor/loadSpaceFromStorage');

      if (spaceId) {
        const space = await toJSON(getSpace(spaceId));
        Object.keys(form.value).forEach(key => {
          if (space[key]) {
            form.value[key] = space[key];
          }
        });
        if (form.value.short_day_price !== form.value.half_day_price) {
          form.value.showCustomPrice = true;
        }
        formLoaded.value = cloneDeep(form.value);
      }

      loaded.value = true;
    });

    return {
      automaticPrices,
      canContinue,
      dataLoaded,
      form,
      loaded,
      renderChart,
      checkErrors,
      generateChartData,
      generateChartOptions,
      mainAction,
      reset,
      setHalfDayPrice,
      toggleCustomPrice
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.space-pricing {
  &-form {
    .day-price-input::v-deep {
      .label {
        display: flex;
        .popover {
          @include mixins.font-14px-20lh-Regular;
          &-icon {
            margin-left: 16px;
            font-size: initial;
            color: var.$blue-1;
            cursor: pointer;
          }
        }
      }
    }
    .radio {
      padding: 28px 0 28px 10px;

      .radio-option {
        .radio-label {
          flex: 1;
          padding: 12px 0;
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

        .radio-description {
          border-bottom: var.$border-1-dark-4;

          &.inline {
            border-bottom: none;
          }
        }
      }
    }

    .chart ::v-deep {
      #line-chart {
        height: 200px !important;
        width: 100% !important;
      }
    }

    .switcher {
      display: flex;
      margin-top: 10px;

      button {
        background-color: transparent;
        border: var.$border-2-blue-4;
        padding: 0;
        width: 76px;
        height: 30px;
        cursor: pointer;
        @include mixins.font-12px-18lh-Bold-Upper;
        @include mixins.flex-center;

        &:disabled {
          cursor: not-allowed;
          border: var.$border-2-gray;
        }

        &:first-child {
          border-bottom-left-radius: 4px;
          border-top-left-radius: 4px;
        }

        &:last-child {
          border-bottom-right-radius: 4px;
          border-top-right-radius: 4px;
        }

        &.active {
          background-color: var.$blue-4;

          &:disabled {
            background-color: var.$gray-border;
          }
        }
      }
    }
  }

  .reset {
    width: auto;
    margin-bottom: 24px;
  }

  .info {
    padding: 16px;
    background-color: var.$dark-5;
    margin-bottom: 20px;
    border-radius: 4px;
    @include mixins.font-16px-22lh-Regular;
  }

  &__toggle {
    margin: 15px 0;
    width: 190px;
    cursor: pointer;
  }

  #service_break {
    ::v-deep {
      input {
        color: var.$dark-1;
      }
    }
  }

  @media #{var.$small} {
    .space-pricing-form {
      .form-input {
        ::v-deep .required {
          left: 0;
        }

        ::v-deep .label {
          padding-left: 10px;
        }

        .inputs {
          flex-wrap: wrap;

          .input-group {
            flex: 0 0 35%;
            width: 100%;
          }

          .service-fee {
            flex: 0 0 auto;
          }
        }
      }
    }
  }

  @media #{var.$small-s} {
    .space-pricing-form {
      .form-input {
        ::v-deep .inputs {
          margin-bottom: 50px;
        }
      }
    }
  }
}
</style>
