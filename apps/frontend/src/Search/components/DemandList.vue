<template>
  <ul
    v-if="demands"
    :class="['demand-list-items', size, { 'column-view': columnView }]"
    @scroll="scrollList"
  >
    <ListItem
      v-for="{ name, id, available } in demands"
      :key="id"
      :class="[
        'demand-list__item',
        { 'demand-list__item--disabled': !available }
      ]"
    >
      <template #main-content>
        <WMCheckbox
          :disabled="!available"
          :value="features[name]"
          :class="[
            'demand-list__checkbox ',
            { ['demand-list__checkbox--disabled']: !available }
          ]"
          @input="onChange($event, name)"
        >
          <div class="demand-list-checkbox">
            <div class="demand-list-checkbox__content">
              <p class="demand-list-checkbox__title">
                {{ $t(`filter.${type}.${name}.title`) }}
              </p>
              <p
                v-if="size === 'big'"
                class="demand-list-checkbox__description"
              >
                {{ $t(`filter.${type}.${name}.description`) }}
              </p>
            </div>
            <div v-if="size === 'big'" class="demand-list-checkbox__image">
              <i :class="`icon-config_${name.toLowerCase()}`" />
            </div>
          </div>
        </WMCheckbox>
      </template>
    </ListItem>
  </ul>
</template>

<script lang="ts">
import {
  defineComponent,
  computed,
  reactive,
  watch,
  onBeforeUnmount
} from '@vue/composition-api';
import Maybe from 'graphql/tsutils/Maybe';
import groupBy from 'lodash/groupBy';
import mapValues from 'lodash/mapValues';
import ListItem from '@/uikit/ListItem.vue';

export default defineComponent({
  components: {
    ListItem
  },
  props: {
    type: {
      type: String as () => Maybe<'facility' | 'configurations' | 'activities' | 'feature'>,
      default: null
    },
    size: {
      type: String as () => 'small' | 'big',
      default: 'small'
    },
    value: {
      type: Array as () => Array<number>,
      default: () => []
    },
    demands: {
      type: Array as () => Array<{
        name: string;
        id: number;
        available?: boolean;
      }>,
      default: null
    },
    scrollStatus: {
      type: Boolean
    },
    columnView: {
      type: Boolean,
      default: false
    }
  },
  setup({ value, demands, scrollStatus }, { emit }) {
    const normalized = computed(() => groupBy(demands, item => item.name));
    let features = reactive({});

    watch(
      () => normalized.value,
      () => {
        features = reactive(
          mapValues(normalized.value, ([{ id }]) => value && value.includes(id))
        );
      },
      { immediate: true }
    );

    const onChange = (value: boolean, name: string) => {
      features[name] = value;

      const results = Object.entries(features)
        .filter(([_, value]) => value)
        .map(([key]) => normalized.value?.[key]?.[0]?.id);

      emit('input', results);
    };

    const scrollList = e => {
      emit('onScroll', {
        bottom:
          e.target.scrollHeight - e.target.scrollTop - e.target.offsetHeight >
          1,
        top: e.target.scrollTop !== 0
      });
    };

    onBeforeUnmount(() => {
      emit('onScroll', {
        bottom: true,
        top: false
      });
    });

    return {
      features,
      onChange,
      scrollList
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.demand-list {
  &-checkbox {
    display: flex;
    align-items: flex-start;
    width: 100%;
    justify-content: space-between;

    &__description {
      padding-top: 15px;
      text-align: left;
      @include mixins.font-16px-22lh-Regular;
      color: var.$dark-2;
      word-break: break-word;
    }
    &__title {
      padding: 8px 0;
      text-align: left;
      @include mixins.font-18px-24lh-Regular;
      font-weight: 500;
      display: table-cell;
      white-space: nowrap;
      text-overflow: ellipsis;
      overflow: hidden;
    }
    &__image {
      font-size: 5em;
      margin: 5px;
    }
  }

  &__checkbox {
    padding: 19px 0 19px 21px;
    margin-left: -21px;
    width: 100%;
    &:hover,
    &.active {
      background-color: var.$gray-bg;
    }
    @media #{var.$small} {
      padding-left: 0;
      margin-left: 0;
    }
    &--disabled {
      filter: blur(1.5px);
    }
  }
  &-items {
    overflow-y: auto;
    &.small {
      overflow-y: scroll;

      @media (min-width: 1201px) {
        padding-top: 24px;
      }

      .demand-list__checkbox {
        padding: 0 0 0 4px;
        align-items: center;
        &:hover,
        &.active {
          background-color: var.$gray-bg;
        }
      }
      .demand-list-checkbox {
        align-items: center;
        &__content {
          display: table;
          table-layout: fixed;
          width: 100%;
        }
      }
    }
    .list-item::v-deep {
      &:last-child,
      &:nth-last-child(2):nth-child(odd) {
        border-bottom: 0;
      }
    }
  }
}
.column-view {
  li {
    width: 50%;
    float: left;
  }
}
</style>
