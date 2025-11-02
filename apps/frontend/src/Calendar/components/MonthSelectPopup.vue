<template>
  <div class="calendar-popup">
    <div class="year">{{ info.year }}</div>
    <div class="title" @click="showPopup">
      {{ info.title }}
      <i
        :class="[
          'fa-solid fa-chevron-down fa-xs',
          {
            visible: visible
          }
        ]"
      ></i>
    </div>
    <div v-if="visible" class="popup-background" @click="closePopup" />
    <transition name="popup">
      <div v-if="visible" class="popup">
        <div class="controls">
          <div class="controls-item left">
            <i
              class="fa-solid fa-chevron-left fa-xs"
              @click="decrementYear"
            ></i>
          </div>
          <div class="controls-year">{{ year }}</div>
          <div class="controls-item right">
            <i
              class="fa-solid fa-chevron-right fa-xs"
              @click="incrementYear"
            ></i>
          </div>
        </div>
        <div class="month-container">
          <div
            v-for="(m, index) in months"
            :key="index"
            :class="[
              'month',
              {
                'is-current': m.isCurMonth
              }
            ]"
            @click="selectMonth(m.value)"
          >
            {{ m.name }}
          </div>
        </div>
      </div>
    </transition>
  </div>
</template>

<script lang="ts">
import {
  computed,
  defineComponent,
  ref,
  watch,
  SetupContext
} from '@vue/composition-api';
import { map } from 'lodash';
import { momentObj } from '@/util/dates';
import vClickOutside from 'v-click-outside';

type Month = {
  name: string;
  value: number;
  isCurMonth: boolean;
};

//TODO: POPUP FOR MONTH AND WEEK CHANGE
export default defineComponent({
  name: 'Popup',
  directives: {
    clickOutside: vClickOutside.directives
  },
  props: {
    info: { type: Object as () => any, default: () => {} },
    currentDate: { type: String, default: '' }
  },
  setup(props, context: SetupContext) {
    const { emit } = context;
    const visible = ref<boolean>(false);
    const month = ref<number>(0);
    const year = ref<number>(0);

    const months = computed(() => {
      return map(globalThis.$moment.monthsShort('-MMM-'), (month, index) => {
        return {
          name: month,
          value: Number(index) + 1,
          isCurMonth: month.value === index
        };
      }) as Month[];
    });

    const closePopup = (): void => {
      visible.value = false;
    };

    const incrementYear = (): void => {
      year.value += 1;
    };

    const decrementYear = (): void => {
      year.value -= 1;
    };

    const showPopup = (): void => {
      visible.value = !visible.value;
    };

    const selectMonth = (_month: number): void => {
      month.value = _month;
      visible.value = false;
      emit('popup-change-month', `${year.value}-${month.value}-01`);
    };

    watch(
      () => props.currentDate,
      () => {
        const formattedDate = momentObj(props.currentDate);
        year.value = formattedDate.year();
        month.value = formattedDate.month();
      },
      { immediate: true }
    );

    return {
      month,
      months,
      visible,
      year,
      closePopup,
      decrementYear,
      incrementYear,
      selectMonth,
      showPopup
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.calendar-popup {
  position: relative;
  .popup-background {
    position: fixed;
    top: 0;
    left: 0;
    width: 100%;
    height: 100%;
    z-index: 11;
  }
  .popup {
    position: absolute;
    width: 220px;
    height: 220px;
    background-color: rgb(36, 35, 35);
    color: var.$white;
    padding: 16px 10px 10px;
    z-index: 12;
    font-size: 16px;
    top: 70px;
    left: -36px;
    border-radius: 4px;
    box-sizing: border-box;
    transition: all 0.3s;
    box-shadow: 0 15px 30px rgba(0, 0, 0, 0.6);
    user-select: none;
  }
  .controls {
    display: flex;
    justify-content: space-between;
    margin-bottom: 20px;
    .controls-item {
      padding: 0 6px;
      cursor: pointer;
      &.left {
        text-align: left;
      }
      &.right {
        text-align: right;
      }
    }
  }
}
.month-container {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 2px 5px;
  .month {
    cursor: pointer;
    padding: 8px 0;
    &:hover {
      background-color: rgb(73, 72, 72);
      border-radius: 4px;
    }
    &.is-current {
      background-color: rgb(73, 72, 72);
    }
  }
}

.header-center {
  text-align: center;
  display: flex;
  flex-direction: column;

  .year {
    color: var.$dark-2;
    @include mixins.font-14px-20lh-Regular;
    line-height: 14px;
  }
  .title {
    color: var.$dark-1;
    @include mixins.font-20px-26lh-Regular;
    cursor: pointer;
    margin-top: 10px;

    .fa-chevron-down {
      margin-left: 10px;
      transition: transform 0.3s;
    }

    .visible {
      transform: rotate(180deg);
    }
  }
  .transform {
    transform: rotate(180deg);
  }

  .popup-enter,
  .popup-leave-to {
    height: 0;
  }
  .popup-enter-active {
    transition: all 0.3s;
  }
  .popup-leave-active {
    transition: all 0.1s;
  }
}
</style>
