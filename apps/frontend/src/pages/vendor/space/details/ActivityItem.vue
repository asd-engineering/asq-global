<template>
  <div class="activity-item-container">
    <div class="activity-item">
      <div class="content">
        <FormCheckbox v-model="checkboxValue">
          {{
            $t(
              `components.activities_selector.options.${activity.category_name}.label_checkbox`
            )
          }}
        </FormCheckbox>
        <div class="container">
          <p class="description">
            {{
              $t(
                `components.activities_selector.options.${activity.category_name}.label_description`
              )
            }}
          </p>
        </div>
      </div>
    </div>
  </div>
</template>

<script lang="ts">
import { defineComponent, ref, watch } from '@vue/composition-api';
import FormCheckbox from '@/shared/components/form/FormCheckbox.vue';

export default defineComponent({
  components: {
    FormCheckbox
  },
  props: {
    value: {
      type: Boolean,
      default: false
    },
    activity: {
      type: Object as () => any,
      default: () => {}
    }
  },
  setup(props, { emit }) {
    const checkboxValue = ref<boolean>(props.value);

    watch(
      () => props.value,
      () => {
        checkboxValue.value = props.value;
      },
      { immediate: true }
    );

    watch(
      () => checkboxValue.value,
      () => {
        emit('input', checkboxValue.value);
      },
      { immediate: true }
    );

    return {
      checkboxValue
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.activity-item-container {
  width: 100%;
  border-bottom: var.$border-1-dark-4;
}

.activity-item {
  width: 100%;
  display: flex;
  align-items: stretch;
  justify-content: space-between;

  .content {
    flex-grow: 1;
  }

  .icon-container {
    border-bottom: var.$border-1-dark-4;
    padding-left: 8px;

    &.expanded {
      border-bottom: none;
    }

    .icon {
      border: var.$border-1-dark-4;
      box-sizing: border-box;
      border-radius: 4px;
      width: 100px;
      height: 74px;
      background-image: url('http://www.fairhill.net/_Media/dscn0496_hr.jpeg');
      background-size: cover;
      background-position: center center;
    }
  }

  .container {
    margin-top: 6px;
    margin-left: 26px;
    padding-bottom: 13px;

    &.expanded {
      border-bottom: none;
    }
  }

  .form-checkbox ::v-deep {
    .label {
      @include mixins.font-18px-24lh-Medium;
    }
  }
}
.size-toggle {
  height: 36px;
  background-color: transparent;
  border: none;
  padding: 0;
  @include mixins.flex-center;
  @include mixins.font-12px-18lh-Bold-Upper;

  img {
    margin-left: 14px;
  }

  &.expanded {
    img {
      transform: rotate(180deg);
    }
  }
}
</style>
