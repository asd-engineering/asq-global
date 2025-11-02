<template>
  <div v-if="spaces.length" class="space-selector">
    <div class="space-selector--header">
      <p class="space-selector--toggler" @click="triggerSpaceSelect">
        <span style="margin-right: 5px">{{
          $t('components.space_selector.spaces')
        }}</span>
        <i
          :class="{
            'fa-solid fa-chevron-down fa-xs': !open,
            'fa-solid fa-chevron-up fa-xs': open
          }"
        />
      </p>
      <div class="space-selector--selected-list">
        <span
          v-if="spaces.length === selectedSpaceIds.length"
          class="selected-space-item"
          >{{ $t('components.space_selector.whole_venue') }}</span
        >
        <span
          v-for="space in selectedSpacesList"
          v-else
          :key="space.id"
          class="selected-space-item"
          >{{ space.name }}</span
        >
      </div>
    </div>
    <ul
      v-if="open"
      v-click-outside="triggerSpaceSelect"
      class="space-selector--popup spaces-list"
    >
      <li class="spaces-list--select-all">
        <WMCheckbox
          :value="spaces.length === selectedSpaceIds.length"
          size="small"
          :label="$t('components.space_selector.select_all')"
          @input="handleSelectAll($event)"
        />
      </li>
      <SpaceOption
        v-for="space in spaces"
        :key="space.id"
        :selected="selectedSpaceIds.includes(space.id)"
        :space="space"
        @change="handleSpaceSelected($event, space)"
      />
    </ul>
  </div>
</template>

<script lang="ts">
import { defineComponent, computed, ref, watch, SetupContext } from '@vue/composition-api';
import SpaceOption from '@/components/SpaceSelector/SpaceOption.vue';
import { Space } from '@/generated-types/graphql.types';
import vClickOutside from 'v-click-outside';

export default defineComponent({
  components: {
    SpaceOption
  },
  directives: {
    clickOutside: vClickOutside.directive
  },
  props: {
    allVenueSpaces: {
      type: Array as () => Array<Space>,
      default: () => []
    },
    preselected: {
      type: Boolean,
      default: false
    }
  },
  setup(props: unknown, context: SetupContext) {
    const { emit } = context;
    const open = ref<boolean>(false);
    const selectedSpaceIds = ref<number[]>([]);

    const spaces = computed(() => {
      return (
        props.allVenueSpaces?.map(s => ({
          name: s?.internal_name,
          id: s?.space_id
        })) || []
      );
    });

    const handleSpaceSelected = (isSelected, { id }) => {
      if (isSelected) {
        selectedSpaceIds.value.push(id);
      } else {
        const index = selectedSpaceIds.value.indexOf(id);
        if (index > -1) {
          // only splice array when item is found
          selectedSpaceIds.value.splice(index, 1); // 2nd parameter means remove one item only
        }
      }

      emit('input', selectedSpaceIds.value);
    };

    const handleSelectAll = (allSelected = true) => {
      if (allSelected) {
        selectedSpaceIds.value = props.allVenueSpaces?.map(s => s?.space_id);
      } else {
        selectedSpaceIds.value = [];
      }

      emit('input', selectedSpaceIds.value);
    };

    const triggerSpaceSelect = () => (open.value = !open.value);

    watch(
      () => props.allVenueSpaces,
      () => {
        if (props.allVenueSpaces?.length && props.preselected) {
          handleSelectAll(true);
        }
      },
      { immediate: true }
    );

    const selectedSpacesList = computed(
      () =>
        spaces.value?.filter(s => selectedSpaceIds.value.includes(s.id)) || []
    );

    return {
      open,
      selectedSpaceIds,
      selectedSpacesList,
      spaces,
      handleSelectAll,
      handleSpaceSelected,
      triggerSpaceSelect
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.space-selector {
  position: relative;
  display: flex;
  flex-direction: column;

  &--header {
    display: flex;
    flex-direction: row;
    align-items: center;
  }

  &--selected-list {
    display: flex;
    flex-direction: row;
    margin-left: 22px;

    .selected-space-item {
      border-radius: 4px;
      border: var.$border-1-gray;
      background: var.$green-2;
      @include mixins.font-14px-20lh-Medium();
      padding: 3px 10px;

      &:not(:last-of-type) {
        margin-right: 8px;
      }
    }
  }

  &--popup {
    z-index: 3;
    background: var.$white;
    border: var.$border-1-gray;
    position: absolute;
    top: 40px;
    transform: translateY(5px);
    left: 0;
    max-height: 371px;
    overflow-y: scroll;
    box-shadow: 0 4px 10px rgba(0, 0, 0, 0.18);
    border-radius: 4px;
    padding: 17px;
    width: 442px;

    @media #{var.$small} {
      width: 100%;
    }
  }

  &--toggler {
    @include mixins.font-18px-24lh-Medium();
    text-transform: capitalize;
    position: relative;
    max-width: 80px;
    padding-right: 10px;

    &:hover {
      cursor: pointer;
    }

    .fa-solid {
      position: absolute;
      right: -10px;
      top: 50%;
      transform: translateY(-50%);
    }
  }

  .spaces-list {
    list-style-type: none;

    &--select-all {
      border-bottom: var.$border-1-gray;
      padding-bottom: 11px;
      margin-bottom: 15px;
      @include mixins.font-14px-20lh-Medium();

      ::v-deep {
        .checkbox {
          align-items: center;
          padding: 0;
        }
      }
    }
  }
}
</style>
