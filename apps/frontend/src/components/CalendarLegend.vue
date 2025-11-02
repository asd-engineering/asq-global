<template>
  <div class="legend">
    <div v-for="item in items" :key="item">
      <div :class="`cell ${item}`" />
      <div :class="`cell-label`">
        {{ $t(`booking.availability.legend.${mode}.${item}`) }}
      </div>
    </div>
  </div>
</template>

<script lang="ts">
import { computed, defineComponent } from '@vue/composition-api';
import { CalendarMode } from '@/components/component.types';

const LIST = {
  month: ['today', 'opened', 'selected', 'month-closed', 'partially', 'past'],
  week: ['opened', 'selected', 'week-closed', 'past']
};

export default defineComponent({
  props: {
    mode: {
      type: String as () => CalendarMode,
      default: 'month'
    }
  },
  setup(props: unknown) {
    return {
      items: computed(() => LIST[props.mode])
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';

.legend {
  display: flex;

  > div {
    margin-left: 20px;
    position: relative;
    display: flex;
    align-items: center;

    .cell {
      width: 45px;
      height: 45px;
      border: var.$border-1-dark-3;
      margin: 0 10px 3px 0;
    }

    .selected {
      background-color: var.$blue-1;
      border-color: var.$blue-1;
    }

    .month-closed {
      background: repeating-linear-gradient(
        45deg,
        var.$white,
        var.$white 0.35rem,
        var.$dark-3 0.15rem,
        var.$dark-3 0.45rem
      );
    }

    .partially {
      background: repeating-linear-gradient(
        45deg,
        var.$white,
        var.$white 0.35rem,
        var.$dark-3 0.15rem,
        var.$dark-3 0.45rem
      );
      position: relative;

      &:before {
        content: '';
        position: absolute;
        left: 0;
        top: 0;
        width: 0;
        height: 0;
        border-left: 44px solid transparent;
        border-top: 45px solid var.$white;
        clear: both;
      }
    }

    .today {
      background: var.$dark-1;
    }

    .week-closed {
      background: repeating-linear-gradient(
          -45deg,
          transparent,
          transparent 0.35rem,
          var.$dark-3 0.05rem,
          var.$dark-4 0.55rem
        ),
        repeating-linear-gradient(
          45deg,
          transparent,
          transparent 0.35rem,
          var.$dark-3 0.05rem,
          var.$dark-4 0.55rem
        );
    }

    .past {
      background: var.$gray-bg;
    }
  }

  @media #{var.$medium}, #{var.$small} {
    width: 100%;
    justify-content: center;
    flex-wrap: wrap;
  }

  @media #{var.$medium} {
    > div {
      flex: 0 0 45vw;
    }
  }

  @media #{var.$small} {
    > div {
      flex: 0 0 40vw;
    }
  }

  @media #{var.$small-s} {
    > div {
      flex: 0 0 100%;
    }
  }
}
</style>
