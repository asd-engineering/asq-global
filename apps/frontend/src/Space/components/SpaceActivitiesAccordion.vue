<template>
  <div v-if="activities.length" class="supported-activities">
    <header
      class="activities-accordion-header"
      :class="{ collapsed }"
      @click="toggle"
    >
      <span class="header-title">{{
        $t('customer.space.activities.activities')
      }}</span>
      <i
        :class="`fa-solid fa-chevron-down ${
          collapsed ? 'collapsed' : ''
        } header-arrow`"
      />
    </header>
    <transition name="collapse">
      <div v-if="!collapsed">
        <div class="items-list activity-list">
          <div
            v-for="(activity, index) in activities"
            :key="`${index}${activity.category_id}`"
            class="list-item"
          >
            <div class="activity-item">
              <div class="activity-item__title">
                {{
                  $t(
                    `filter.activity.${activity.category_name.toLowerCase()}.title`
                  )
                }}
              </div>
              <span class="activity-item__description">
                {{
                  $t(
                    `filter.activity.${activity.category_name.toLowerCase()}.description`
                  )
                }}
              </span>
            </div>
          </div>
        </div>
      </div>
    </transition>
  </div>
</template>

<script lang="ts">
import { defineComponent, ref } from '@vue/composition-api';
import { SpaceCategory } from '@/generated-types/graphql.types';

export default defineComponent({
  name: 'SpaceActivitiesAccordion',
  props: {
    activities: {
      type: Array as () => SpaceCategory[],
      default: () => [] as SpaceCategory[]
    }
  },
  setup() {
    const collapsed = ref<boolean>(true);

    const toggle = (event: Event): void => {
      event.preventDefault();
      collapsed.value = !collapsed.value;
    };

    return {
      collapsed,
      toggle
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.supported-activities {
  margin-bottom: 40px;
}

.activities-accordion-header {
  display: flex;
  justify-content: left;
  align-items: center;
  padding: 15px 15px 15px 0;
  border-bottom: var.$border-1-dark-4;
  user-select: none;

  &:not(.collapsed) {
    border-bottom-color: var.$dark-1;
  }

  &:hover {
    cursor: pointer;
  }

  .header-title {
    font-size: 20px;
  }

  .header-arrow {
    margin-left: auto;
    transition: transform 0.3s ease;
    &:not(.collapsed) {
      transform: rotate(180deg);
    }
  }
}

.list-item {
  display: flex;
  width: 100%;
  padding-top: 24px;
  padding-bottom: 12px;
  align-items: flex-start;
  border-bottom: var.$border-1-dark-4;
}

.activity-item {
  display: flex;
  align-items: center;
  &__title {
    @include mixins.font-16px-22lh-Regular;
    min-width: 120px;
    margin-right: 20px;
    @media #{var.$small} {
      @include mixins.font-18px-24lh-Regular;
    }
  }

  &__description {
    @include mixins.font-14px-20lh-Regular;
    color: var.$dark-2;
    @media #{var.$small} {
      @include mixins.font-16px-22lh-Regular;
    }
  }
}
</style>
