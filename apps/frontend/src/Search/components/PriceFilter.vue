<template xmlns:v-slot="http://www.w3.org/1999/XSL/Transform">
  <div class="price-filter">
    <span class="price-filter-title"> {{ $t('filter.price.title') }}: </span>
    <span class="price-filter-info">
      {{ range[0] | currency('EUR', { maximumFractionDigits: 0 }) }} –
      {{ range[1] | currency('EUR', { maximumFractionDigits: 0 }) }}
    </span>
    <LineChart
      ref="lineChartRef"
      class="price-filter-chart"
      :chart-data="{
        labels: availablePriceRange,
        datasets: [
          {
            pointBackgroundColor: 'transparent',
            pointBorderColor: 'transparent',
            data: selectedPriceRange
          },
          {
            pointBackgroundColor: 'transparent',
            pointBorderColor: 'transparent',
            data: availablePriceRange
          }
        ]
      }"
    />
    <vue-slider
      v-model="range"
      tooltip="none"
      :interval="sliderInterval"
      :enable-cross="false"
      :min="histogram && histogram.minPrice"
      :max="histogram && histogram.maxPrice"
      :rail-style="{ backgroundColor: '#A6DFF7', height: '1px' }"
      :process-style="{ backgroundColor: '#0190CE', height: '1px' }"
    >
      <template #dot="{ focus }">
        <div :class="['custom-dot', { focus }]">||</div>
      </template>
    </vue-slider>
    <span class="price-filter__count">
      {{ $tc('filter.price.space', totalCount) }}
    </span>
    <span class="price-filter__description">
      {{ $t('filter.price.description') }}
    </span>
  </div>
</template>
<script lang="ts">
import LineChart from '@/Search/components/LineChart';
import { defineComponent, computed, ref, watch } from '@vue/composition-api';
import {
  VenueFindFiltersInput,
  VenueFindResponsePriceHistogram,
  Maybe
} from '@/generated-types/graphql.types';
import inRange from 'lodash/inRange';
import { Undefined, Nullable } from '@/typings/global';

type PriceFilter = Pick<VenueFindFiltersInput, 'priceFrom' | 'priceTo'>;

type PriceHistogram = VenueFindResponsePriceHistogram;

export default defineComponent({
  components: {
    LineChart
  },
  props: {
    value: {
      type: Object as () => PriceFilter,
      default: null
    },
    histogram: {
      type: Object as () => Maybe<PriceHistogram>,
      default: null
    }
  },
  setup(props, { emit }) {
    let selectedPriceRange = ref<Undefined<Nullable<number>>[] | undefined>(
      undefined
    );

    const range = computed({
      get: () => [
        props.value.priceFrom! < props.histogram?.minPrice!
          ? props.histogram?.minPrice
          : props.value.priceFrom,
        props.value.priceTo !== null &&
        props.value.priceTo! < props.histogram?.maxPrice!
          ? props.value.priceTo
          : props.histogram?.maxPrice
      ],
      set: ([from, to]) => {
        const priceTo =
          to! > props.histogram?.maxPrice! ? props.histogram?.maxPrice : to;
        const priceFrom =
          from! < props.histogram?.minPrice! ? props.histogram?.minPrice : from;
        emit('input', {
          priceTo,
          priceFrom
        });
      }
    });

    const availablePriceRange = computed(() =>
      props.histogram?.bins?.map(bin => bin?.count)
    );

    watch(
      range,
      ([priceFrom, priceTo]) => {
        selectedPriceRange.value = props.histogram?.bins?.map(bin =>
          bin?.to &&
          (inRange(bin?.to, priceTo!, priceFrom!) || bin?.to === priceTo)
            ? bin?.count
            : null
        );
      },
      { immediate: true }
    );

    const totalCount = computed(() =>
      selectedPriceRange?.value?.reduce(
        (acc: number, item) => (item ? acc + item : acc),
        0
      )
    );

    // https://github.com/NightCatSama/vue-slider-component/issues/352
    const sliderInterval = 0.01;

    return {
      range,
      availablePriceRange,
      selectedPriceRange,
      totalCount,
      sliderInterval
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.custom-dot {
  @include mixins.flex-center;

  color: var.$blue-3;
  font-size: 80%;
  line-height: 80%;
  width: 20px;
  height: 20px;
  border-radius: 50%;
  background-color: var.$white;
  transition: all 0.3s;
  border: var.$border-1-blue-3;
  margin-left: -4px;
  margin-top: -4px;
  box-shadow: 0 4px 18px rgba(0, 159, 227, 0.2);
  cursor: grab;
  &.focus {
    cursor: grabbing;
  }
}
.price-filter {
  display: flex;
  flex-direction: column;
  margin-bottom: 10px;
  padding: 24px 32px 0;
  overflow-y: scroll;

  .vue-slider {
    margin-top: -17px;
  }

  &-info,
  &-title {
    text-align: center;
    @include mixins.font-20px-26lh-Regular;
    font-weight: 500;
  }

  &__count {
    @include mixins.font-18px-24lh-Regular;
    font-weight: 500;
    color: var.$dark-3;
    margin-top: 15px;
    display: inline-block;
    text-align: center;
  }

  &__description {
    @include mixins.font-18px-24lh-Regular;
    font-weight: 500;
    display: inline-block;
    text-align: center;
    margin-top: 40px;
  }

  &-chart {
    margin-top: 20px;
    width: 100%;
    margin-left: -5px;
    height: 150px;

    @media #{var.$small} {
      width: calc(100% + 10px);
      height: 85px;
    }
  }

  .chartjs-render-monitor {
    height: 160px !important;
  }

  &-control {
    @include mixins.flex-column-start;
    @include mixins.font-18px-24lh-Medium;
    @include mixins.flex-end-between;
    margin-top: 22px;

    &-count {
      color: var.$dark-3;
    }
    &-apply {
      color: var.$blue-2;
      cursor: pointer;
    }
  }
  @media #{var.$small} {
    padding: 24px 0 14px 0;
    position: relative;
    margin-top: 0;
    margin-left: 0;
    width: 100%;
    box-shadow: none;
    border-bottom: var.$border-1-dark-4;
    &-text {
      margin-right: auto;
    }
    &-control-apply {
      display: none;
    }
  }
}
</style>
