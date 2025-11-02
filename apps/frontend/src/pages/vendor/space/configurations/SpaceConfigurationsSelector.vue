<template>
  <div class="space-configurations-selector form-input">
    <div class="configuration-label">
      <span v-if="required" class="required">*</span>
      <span>{{ label }}</span>
    </div>
    <div v-if="error" class="error">
      {{ error }}
    </div>
    <div
      v-for="(configuration, name) in configurations"
      :id="`check-${configuration.configuration_type}`.toLowerCase()"
      :key="name"
      :class="{ checked: configuration.checked }"
      class="space-configurations-item"
    >
      <div class="top">
        <div class="left">
          <div v-if="$mq && $mq.desktop" class="configuration_helper">
            <i
              :class="`icon-config_${configuration.configuration_type.toLowerCase()}`"
            />
          </div>
          <FormCheckbox
            v-model="configuration.checked"
            @click="onCheck(configuration)"
          >
            {{
              $t(
                `components.space_configurations_selector.items.${
                  SPACE_CONFIGURATIONS[configuration.configuration_type]
                }.label_checkbox`
              )
            }}
          </FormCheckbox>
          <div class="description">
            {{
              $t(
                `components.space_configurations_selector.items.${
                  SPACE_CONFIGURATIONS[configuration.configuration_type]
                }.label_description`
              )
            }}
          </div>
        </div>
      </div>
      <div v-if="configuration.checked" class="bottom">
        <div class="switcher" :class="{ disabled: configurationsDisabled }">
          <Toggle
            :value="configuration.custom"
            :disabled="configurationsDisabled"
            @input="
              () =>
                configuration.custom
                  ? onMakeDefault(configuration)
                  : onMakeCustom(configuration)
            "
          >
            <Option
              :label="
                $t(
                  'components.space_configurations_selector.default_switcher.default'
                )
              "
              :value="false"
            />
            <Option
              :label="
                $t(
                  'components.space_configurations_selector.default_switcher.on_request'
                )
              "
              :value="true"
            />
          </Toggle>
        </div>
        <FormIncrementedInput
          v-model="configuration.attendees"
          required
          :min-value="1"
          :max-value="999"
          :max-length="3"
          input-number-min-zero
          :items-name="
            $t(
              'components.space_configurations_selector.input_placeholder_attendees'
            )
          "
          class="attendees"
          :placeholder="
            $t(
              'components.space_configurations_selector.input_placeholder_attendees_empty'
            )
          "
        />
        <PriceInput
          v-if="configuration.custom"
          v-model="configuration.price"
          :placeholder="0"
          advertised
          :max="999.99"
        />
      </div>
    </div>
  </div>
</template>

<script lang="ts">
import {
  defineComponent,
  computed,
  ref,
  watch,
  PropType
} from '@vue/composition-api';
import PriceInput from '@/uikit/PriceInput.vue';
import FormIncrementedInput from '@/shared/components/form/FormIncrementedInput.vue';
import FormCheckbox from '@/shared/components/form/FormCheckbox.vue';
import Toggle, { Option } from '@/uikit/Toggle.vue';
import { SPACE_CONFIGURATIONS } from '@/shared/const';
import { Translation } from '@/typings/general';

export default defineComponent({
  components: {
    PriceInput,
    FormCheckbox,
    FormIncrementedInput,
    Toggle,
    Option
  },
  props: {
    label: {
      type: [String, Object] as PropType<Translation>,
      default: ''
    },
    required: {
      type: Boolean,
      default: false
    },
    options: {
      type: Array,
      default: () => []
    },
    value: {
      type: Array,
      default: () => []
    },
    error: {
      type: String,
      default: ''
    }
  },
  setup(props, { emit }) {
    const configurations = ref([]);

    const checkedConfigurations = computed(() => {
      return configurations.value.filter(
        configuration => configuration.checked
      );
    });
    const configurationsDisabled = computed(() => {
      return checkedConfigurations.value.length < 2;
    });

    const onMakeDefault = (selectedConfiguration): void => {
      configurations.value.map(configuration => {
        configuration.custom = selectedConfiguration !== configuration;
        if (!configuration.custom) {
          configuration.price = 0;
        }
      });
    };

    const onMakeCustom = (selectedConfiguration): void => {
      if (!selectedConfiguration.custom) {
        selectedConfiguration.custom = true;

        if (checkedConfigurations.value.length > 0) {
          const index =
            checkedConfigurations.value[0] === selectedConfiguration ? 1 : 0;
          checkedConfigurations.value[index].custom = false;
          checkedConfigurations.value[index].price = null;
        }
      }
    };

    const onCheck = (selectedConfiguration): void => {
      if (selectedConfiguration.checked) {
        if (configurationsDisabled.value) {
          onMakeDefault(selectedConfiguration);
        }
      } else {
        onMakeCustom(selectedConfiguration);
      }
    };

    watch(
      () => props.value,
      () => {
        configurations.value = props.value.map(c => {
          const configuration = props.value.find(
            el => el.configuration_id === c.configuration_id
          );
          if (configuration) {
            return configuration;
          }
        });
      },
      { immediate: true }
    );

    watch(
      () => props.options,
      () => {
        if (props.options) {
          configurations.value = props.options.map(c => {
            const configuration = props.value.find(
              el => el.configuration_id === c.configuration_id
            );
            if (configuration) {
              return configuration;
            }
            return {
              checked: false,
              custom: true,
              attendees: null,
              price: null,
              icon: c.icon || '',
              configuration_id: c.configuration_id,
              configuration_type: c.configuration_type
            };
          });
          emit('input', configurations.value);
        }
      },
      { immediate: true }
    );

    return {
      configurations,
      configurationsDisabled,
      SPACE_CONFIGURATIONS,
      onCheck,
      onMakeCustom,
      onMakeDefault
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';
// ToDo: Use isMobile/isTablet function to ensure
// we only use this helper on devices that do NOT use touch.
.configuration_helper {
  font-size: 160px;
  position: absolute;
  background-color: var.$dark-5;
  left: -175px;
  box-sizing: border-box;
  border-radius: 4px;
  display: none;
  padding: 4px;
}

.space-configurations-selector {
  position: relative;

  .error {
    color: var.$red-1;
    margin-top: 8px;
    @include mixins.font-16px-22lh-Regular;
  }

  .configuration-label {
    color: var.$dark-2;
    margin-bottom: 25px;
    @include mixins.font-16px-22lh-Medium;

    .required {
      color: var.$red-1;
      position: absolute;
      left: -12px;
    }

    @media #{var.$small} {
      padding-left: 12px;
      .required {
        left: 0;
      }
    }
  }

  .space-configurations-item {
    padding-bottom: 18px;
    margin-bottom: 14px;
    border-bottom: var.$border-1-dark-4;
    &.checked {
      border-bottom: none;
      padding-bottom: 0;
    }
    .top {
      display: flex;
      align-items: center;
      justify-content: space-between;
      .left {
        .form-checkbox ::v-deep {
          .label {
            @include mixins.font-18px-24lh-Medium;
          }
        }
        .description {
          margin-top: 6px;
          padding-left: 26px;
          color: var.$dark-2;
          @include mixins.font-16px-22lh-Regular;
        }
      }
      // Open configuration helper
      .left:hover .configuration_helper {
        display: flex;
      }
      .right {
        .icon-container {
          padding-left: 8px;
          .icon {
            border: var.$border-1-dark-4;
            box-sizing: border-box;
            border-radius: 4px;
            width: 100px;
            height: 74px;
          }
        }
      }
    }
    .bottom {
      padding-left: 26px;
      .attendees {
        margin-top: 15px;
      }
      .switcher {
        display: flex;
        margin-top: 10px;

        &::v-deep {
          .ui-toggle {
            .ui-toggle-option {
              width: 80px;
            }
          }
        }
      }
    }
  }
}
</style>
