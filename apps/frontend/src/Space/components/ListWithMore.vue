<template>
  <div class="section section-items">
    <span v-if="title" :class="['section-title', { blue: coloredTitle }]">
      {{ title }}
    </span>
    <div
      :class="[
        `items-list ${listType}-list`,
        { 'no-slots': !hasSlotsBeenSelected }
      ]"
    >
      <div
        v-for="(item, index) in list"
        :key="`${index}${item.label}`"
        :class="[`${listType}-item`, { 'no-slots': !hasSlotsBeenSelected }]"
      >
        <SupportedList
          v-if="listType === 'configuration'"
          :item="item"
          :type="type"
          :selected="
            (item && item.configuration_id) ===
            (selectedConfiguration && selectedConfiguration.configuration_id)
          "
          :model-prop-name="modelPropName"
          @click="onToggleConfiguration"
        />
        <ServiceList
          v-if="listType === 'service'"
          :item="item"
          :type="type"
          :model-prop-name="modelPropName"
        />
        <MediumList
          v-if="listType === 'demand'"
          :item="item"
          :type="type"
          :errors="errors"
          :has-slots-been-selected="hasSlotsBeenSelected"
          :on-click-action="onToggleDemand"
        />
      </div>
    </div>
  </div>
</template>

<script lang="ts">
import MediumList from '@/Space/components/MediumList.vue';
import SupportedList from '@/Space/components/SupportedList.vue';
import ServiceList from '@/Space/components/ServiceList.vue';
import { defineComponent, computed, PropType } from '@vue/composition-api';
import { Translation } from '@/typings/general';

export default defineComponent({
  components: {
    MediumList,
    SupportedList,
    ServiceList
  },
  props: {
    type: {
      type: String,
      default: ''
    },
    hasSlotsBeenSelected: {
      type: Boolean,
      default: false
    },
    title: {
      type: [String, Object] as PropType<Translation>,
      default: ''
    },
    coloredTitle: {
      type: Boolean,
      default: false
    },
    list: {
      type: Array as () => any[],
      default: () => []
    },
    updateDemand: {
      type: Function,
      default: () => {}
    },
    removeDemand: {
      type: Function,
      default: () => {}
    },
    listType: {
      type: String,
      default: ''
    },
    modelPropName: {
      type: String,
      default: ''
    },
    errors: {
      type: Array,
      default: () => []
    },
    selectedId: {
      type: Number,
      default: null
    }
  },
  setup(props, { emit }) {
    const onToggleDemand = (item: any, value: any, count: any): void => {
      if (props.updateDemand && props.removeDemand) {
        if (value) {
          props.updateDemand(props.type, item, count);
        } else {
          props.removeDemand(props.type, item);
        }
      }
    };

    const onToggleConfiguration = (item: any): void => {
      emit('updateConfiguration', item);
    };

    return {
      selectedConfiguration: computed(() => {
        if (props.listType !== 'configuration') return null;
        return props.list.find(
          configuration => configuration.configuration_id === props.selectedId
        );
      }),
      onToggleConfiguration,
      onToggleDemand
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.section-items {
  @include mixins.flex-column-stretch-start;
  width: 100%;
  margin: 0 0 20px;
  border: none;

  @media #{var.$small} {
    margin: 0 0 10px;
    @include mixins.font-18px-24lh-Regular;
  }

  .section-title {
    @include mixins.flex-center;
    margin: 0 0 20px;
    border: none;
    width: 100%;

    @include mixins.font-20px-26lh-Regular;
    color: var.$dark-1;

    @media #{var.$small-s} {
      justify-content: center;
    }
  }

  .blue {
    color: var.$blue-2;
  }

  .demand-list {
    @include mixins.flex-column-center;
    flex-wrap: wrap;
    margin: 0;
    border: none;
    padding: 0;
    width: 100%;

    &.no-slots {
      @include mixins.flex-center;
      flex-wrap: wrap;
      margin: 0;
      border: none;
      padding: 0;
      width: 100%;
    }

    .demand-item {
      width: 100%;

      &.no-slots {
        flex: 0 0 auto;
        @include mixins.flex-column-stretch;
        width: 20%;
        height: 80px;
        border: 2px solid var.$gray-border;
        border-radius: 10px;
        margin-right: 10px;
        box-shadow: var.$shadow-dark-6;
        margin-bottom: 10px;

        @media #{var.$medium} {
          width: 15%;
          margin-bottom: 10px;
        }

        @media #{var.$small} {
          width: 45%;
          margin-bottom: 10px;
        }
      }
    }
  }

  .service-list {
    @include mixins.flex-center;
    flex-wrap: wrap;
    margin: 0;
    border: none;
    padding: 0;
    width: 100%;

    .service-item {
      flex: 0 0 auto;
      @include mixins.flex-column-stretch;
      width: 20%;
      height: 80px;
      border: 2px solid var.$gray-border;
      border-radius: 10px;
      margin-right: 10px;
      box-shadow: var.$shadow-dark-6;
      margin-bottom: 10px;

      @media #{var.$medium} {
        width: 15%;
        margin-bottom: 10px;
      }

      @media #{var.$small} {
        width: 45%;
        margin-bottom: 10px;
      }
    }
  }
}
</style>
