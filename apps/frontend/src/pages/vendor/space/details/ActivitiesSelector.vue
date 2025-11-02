<template>
  <div class="activities-selector form-input" :class="{ inline: inline }">
    <ModalPopup
      v-if="isSelectorVisible"
      v-scroll-lock="isSelectorVisible"
      class="scroll-container"
      @close="closeSelector"
    >
      <p class="selector-title">
        {{
          $t(
            isActivitySelected
              ? 'components.activities_selector.label_title_selected'
              : 'components.activities_selector.label_title'
          )
        }}
      </p>
      <div class="selector-list">
        <ActivityItem
          v-for="(activity, name) in activities"
          :key="name"
          v-model="activity.value"
          :activity="activity"
          @input="onSelectorInput"
        />
      </div>
      <WMButton
        v-if="isActivitySelected"
        icon-class-name="fa-solid fa-arrow-right fa-lg"
        @click="closeSelector"
      >
        <span style="margin-left: 5px">
          {{
            spaceId
              ? $t('components.activities_selector.button_confirm')
              : $t('profile.footer.save_changes')
          }}</span
        >
      </WMButton>
    </ModalPopup>
    <div class="label">
      <span v-if="required && inline" class="required">*</span>
      <span>{{ label }}</span>
    </div>
    <div class="select">
      <div v-for="(activity, index) in value" :key="index" class="activity">
        <span style="margin-right: 5px">
          {{
            $t(
              `components.activities_selector.options.${
                activity.category_name || activity
              }.label_checkbox`
            )
          }}
        </span>
        <i class="fa-solid fa-xmark fa-xs" @click="removeActivity(activity)" />
      </div>
      <WMButton
        small
        color="accent"
        class="selector"
        icon-class-name="fa-solid fa-ellipsis-vertical fa-xs"
        @click="openSelector"
      >
        <span style="margin-left: 5px">{{
          $t('components.activities_selector.button_label_primary')
        }}</span>
      </WMButton>
    </div>
    <div v-if="error" class="error">
      {{ error }}
    </div>
  </div>
</template>

<script lang="ts">
import {
  defineComponent,
  computed,
  ref,
  watch,
  PropType,
  SetupContext
} from '@vue/composition-api';
import ModalPopup from '@/shared/components/ModalPopup.vue';
import ActivityItem from '@/pages/vendor/space/details/ActivityItem.vue';
import {
  ActivityType,
  ActivitiesObjectType,
  CategoryType
} from '@/pages/vendor/space/space.types';
import EventBus from '@/shared/services/eventBus';
import { Translation } from '@/typings/general';

export default defineComponent({
  components: {
    ModalPopup,
    ActivityItem
  },
  props: {
    value: {
      type: Array as () => ActivityType[],
      default: () => []
    },
    label: {
      type: [String, Object] as PropType<Translation>,
      default: ''
    },
    required: {
      type: Boolean,
      default: false
    },
    inline: {
      type: Boolean,
      default: false
    },
    error: {
      type: String,
      default: ''
    },
    spaceId: {
      type: String,
      default: ''
    }
  },
  setup(props: any, context: SetupContext) {
    const { emit } = context;
    const isSelectorVisible = ref<boolean>(false);
    const isActivitySelected = ref<boolean>(false);
    const isMounted = ref<boolean>(false);
    const activities = ref<ActivitiesObjectType>({});
    const spaceStaticCategories = computed<CategoryType[]>(
      () => globalThis.$store.getters['$_vendor/spaceStaticCategories']
    );

    watch(
      () => spaceStaticCategories.value,
      () => {
        if (spaceStaticCategories.value.length) {
          spaceStaticCategories.value.forEach(a => {
            activities.value[a.category_name] = {
              value: false,
              id: a.category_id,
              category_name: a.category_name
            };
          });
          if (
            spaceStaticCategories.value.length ===
            Object.keys(activities.value).length
          ) {
            isMounted.value = true;
          }
          props.value.forEach(value => {
            const activity = value.category_name;
            activities.value[activity].value = true;
          });
        }
      },
      { immediate: true }
    );

    watch(
      () => isMounted.value,
      () => {
        props.value.forEach(value => {
          const activity = value.category_name;
          activities.value[activity].value = true;
        });
      },
      { immediate: true }
    );

    watch(
      () => props.value,
      () => {
        if (props.value && isMounted.value) {
          Object.values(activities.value).forEach(el => {
            el.value = false;
          });

          props.value.forEach(value => {
            const activity = value.category_name;
            activities.value[activity].value = true;
          });
        }
      },
      { immediate: true }
    );

    const sendForm = (): void => {
      let arr: ActivityType[] = [];
      Object.values(activities.value).forEach(el => {
        if (el.value) arr.push(el);
      });
      arr.map(el => ({
        category_id: el.id,
        category_name: el.category_name,
        has_mandatory: true
      }));
      emit('input', arr);
    };

    const removeActivity = (activity: ActivityType): void => {
      activities.value[activity.category_name].value = false;
      sendForm();
    };

    const onSelectorInput = (): void => {
      isActivitySelected.value = true;
      sendForm();
    };

    const openSelector = (): void => {
      isSelectorVisible.value = true;
    };

    EventBus.$on('closeActivitiesModal', () => {
      if (isSelectorVisible.value === true) closeSelector();
    });

    const closeSelector = (): void => {
      isSelectorVisible.value = false;
    };

    return {
      activities,
      isActivitySelected,
      isMounted,
      isSelectorVisible,
      closeSelector,
      onSelectorInput,
      openSelector,
      removeActivity
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.activities-selector {
  position: relative;

  .error {
    color: var.$red-1;
    margin-top: 8px;
    @include mixins.font-16px-22lh-Regular;
  }

  &.inline {
    .label {
      color: var.$dark-2;
      margin-bottom: 2px;
      @include mixins.font-16px-22lh-Medium;

      .required {
        position: absolute;
        left: -16px;

        @media #{var.$small} {
          position: relative;
          left: 0;
          margin-right: 5px;
        }
      }
    }
  }

  .scroll-container ::v-deep {
    .modal {
      max-height: 80%;

      @media #{var.$small} {
        max-height: 100%;
      }

      .secondary-button {
        background-color: var.$blue-1;
        border-color: var.$blue-1;
        color: var.$white;
        display: block;
        text-align: center;
        border-radius: 0 0 4px 4px;
      }
    }
  }

  .label {
    color: var.$dark-2;
    margin-bottom: 2px;
    @include mixins.font-16px-22lh-Medium;

    .required {
      color: var.$red-1;
    }
  }
  .select {
    margin-top: 14px;

    .activity {
      border: var.$border-1-dark-4;
      border-radius: 4px;
      padding: 0 14px;
      margin-right: 10px;
      flex-shrink: 0;
      height: 36px;
      @include mixins.font-14px-20lh-Regular;
      @include mixins.flex-center;
      display: inline-flex;
      margin-bottom: 10px;
      box-sizing: border-box;

      i {
        cursor: pointer;
      }
    }
    .selector {
      width: auto;
      color: var.$blue-1;
      display: inline-block;
    }
  }
  .selector-title {
    margin-bottom: 10px;
    @include mixins.font-28px-38lh-Black;

    @media #{var.$small} {
      text-align: center;
    }
  }
  .modal-popup::v-deep {
    .modal {
      padding: 60px 40px 40px;
      @media (max-width: 700px) {
        padding: 60px 20px 40px;
      }
    }
  }
  .selector-list {
    margin-bottom: 24px;
    width: auto;
    display: flex;
    flex-direction: column;
    align-items: flex-start;
    justify-content: flex-start;
  }
}
</style>
