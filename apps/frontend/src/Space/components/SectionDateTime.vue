<template>
  <div class="section-date-time">
    <div class="content">
      <div class="content-header">
        <span class="content-header-title">
          {{ $t('customer.space.date_time.title') }}
        </span>
        <Toggle v-model="mode" class="content-header__toggle">
          <Option :label="$t('common.month')" value="month" />
          <Option :label="$t('common.week')" value="week" />
        </Toggle>
      </div>
      <CalendarBlock
        v-model="mode"
        :space="space"
        :slots="slots"
        :work-time="workTime"
        :spaces-calendar-data="spacesCalendarData"
        class="content-calendar"
        @monthChange="onMonthChange"
      />
    </div>
  </div>
</template>

<script lang="ts">
import CalendarBlock from '@/Calendar/components/CalendarBlock.vue';
import Toggle, { Option } from '@/uikit/Toggle.vue';
import {
  computed,
  defineComponent,
  onMounted,
  reactive,
  ref,
  watch
} from '@vue/composition-api';
import {
  GetSpacesCalendarDataQuery,
  GetSpacesCalendarDataQueryVariables,
  useGetSpacesCalendarDataQuery,
  Space,
  Maybe,
  WorkingTime
} from '@/generated-types/graphql.types';
import { now } from '@/util/dates';
import { SlotsType } from '@/typings/general';
import {
  UseQueryReturn,
  UseQueryOptions
} from '@vue/apollo-composable/dist/useQuery';

export default defineComponent({
  components: {
    CalendarBlock,
    Toggle,
    Option
  },
  props: {
    editable: {
      type: Boolean,
      required: true
    },
    workTime: {
      type: Array as () => Maybe<WorkingTime>[],
      default: () => []
    },
    space: {
      type: Object as () => Space,
      default: () => {}
    },
    slots: {
      type: Object as () => SlotsType,
      default: () => {}
    }
  },
  setup(props) {
    const month = ref<number>(now.month() + 1); // months in Moment().month() start with 0
    const year = ref<number>(now.year());

    const spacesCalendarDataVariables =
      reactive<GetSpacesCalendarDataQueryVariables>({
        months: [month.value],
        spaceIds: null,
        year: year.value,
        bookingEditMode: null
      });

    const spacesCalendarDataOptions = reactive<
      UseQueryOptions<
        GetSpacesCalendarDataQuery,
        GetSpacesCalendarDataQueryVariables
      >
    >({
      enabled: false,
      fetchPolicy: 'no-cache'
    });

    const {
      result: getSpacesCalendarData,
      refetch: refetchSpacesCalendarData
    }: UseQueryReturn<
      GetSpacesCalendarDataQuery,
      GetSpacesCalendarDataQueryVariables
    > = useGetSpacesCalendarDataQuery(
      spacesCalendarDataVariables,
      spacesCalendarDataOptions
    );

    const spacesCalendarData = computed(() => {
      return getSpacesCalendarData?.value?.get_spaces_calendar_data;
    });

    onMounted(() => {
      if (props.editable) {
        spacesCalendarDataVariables.bookingEditMode = {
          booking_id: +sessionStorage.getItem('bookingId')
        };
      }
    });

    watch(
      () => props.space,
      () => {
        if (props.space) {
          spacesCalendarDataVariables.spaceIds = [props.space.space_id];
          spacesCalendarDataOptions.enabled = true;
          refetchSpacesCalendarData(spacesCalendarDataVariables);
        }
      },
      { immediate: true }
    );

    const onMonthChange = (_date: any): void => {
      if (_date && (_date.month !== month.value || _date.year !== year.value)) {
        month.value = _date.month;
        year.value = _date.year;
        spacesCalendarDataVariables.months = [month.value];
        spacesCalendarDataVariables.year = year.value;
        spacesCalendarDataOptions.enabled = true;
        refetchSpacesCalendarData(spacesCalendarDataVariables);
      }
    };

    return { mode: 'week', spacesCalendarData, onMonthChange };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.section-date-time {
  margin: 30px 0;
  @include mixins.padding-10-8;

  @media #{var.$small} {
    margin: 0;
  }

  .content {
    @include mixins.flex-column-start;
    &-header {
      @include mixins.flex-center-between;
      @include mixins.font-20px-26lh-Regular;
      width: 100%;

      &-title {
        color: var.$blue-2;
        @media #{var.$small}, #{var.$medium} {
          margin-bottom: 20px;
        }
      }

      &__toggle {
        cursor: pointer;
        width: 185px;
      }

      @media #{var.$small}, #{var.$medium} {
        @include mixins.flex-column-center;
        .form-radio-buttons {
          width: 100%;
          & > div {
            flex-grow: 1;
          }
        }
      }
    }
    &-calendar {
      width: 100%;
    }
  }
}
</style>
