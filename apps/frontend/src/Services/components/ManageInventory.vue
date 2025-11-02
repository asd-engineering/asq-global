<template>
  <div class="manage-inventory">
    <h1>{{ $t('inventory_management.modal.title_label') }}</h1>
    <form @submit.prevent="submit">
      <div class="manage-inventory-form">
        <ListItem
          :title="
            $t(`filter.facility.${value.system_service_name}.title`)
          "
          :icon-class="`fa-solid fa-${$t(
            `filter.facility.${value.system_service_name}.icon`
          )} fa-xs`"
          :class="['service', value.status]"
          :right-label="$t(`services.button_label_${value.status}`)"
        >
        </ListItem>
        <PriceInput
          data-gtm="manage_inventory_service_price_input"
          :value="service.price"
          :vat="rate"
          service
          advertised
          :max="999.99"
          @input="updateServiceField('price', $event)"
        />
        <div class="toggle-content">
          <Toggle
            v-if="value.order_type === SpaceOrderItemType.PerItemOrPerHour"
            data-gtm="manage_inventory_service_order_type_toggle"
            :value="service.venue_service_order_type"
            class="manage-inventory-form__toggle"
            @input="updateServiceField('venue_service_order_type', $event)"
          >
            <ToggleOption
              :label="
                $t('onboarding.venue.facilities.button_label_each')
              "
              :value="SpaceOrderItemType.PerItem"
            />
            <ToggleOption
              :label="
                $t('onboarding.venue.facilities.button_label_hour')
              "
              :value="SpaceOrderItemType.PerHour"
            />
          </Toggle>
          <div v-else class="order-type-label">
            {{
              $t(
                `filter.facility.order_type.${value.order_type.toLowerCase()}`
              ).toUpperCase()
            }}
          </div>
          <div style="margin: 15px 0 0 15px">
            <Popover :offset="[135, -50]">
              <div><i class="fa-solid fa-circle-question fa-sm" /></div>
              <div slot="content" class="popover-content">
                {{
                  $t(
                    `inventory_management.modal.order_type.${value.order_type.toLowerCase()}.description`
                  )
                }}
              </div>
            </Popover>
          </div>
        </div>
        <WMSelect
          v-model="rate"
          data-gtm="manage_inventory_service_vat_rate_selector"
          :dropdown-data="vatRates"
          :error="getError('vatRate')"
          :placeholder="
            $t(
              'onboarding.organisation_details.input_placeholder_vat_rate'
            )
          "
          class="manage-inventory-form__select"
          inline
          @input="onInput"
        />
        <WMInput
          :value="service.description"
          data-gtm="manage_inventory_service_description_input"
          class="manage-inventory-form__field"
          inline
          :placeholder="
            $t(
              'onboarding.venue.catering.input_placeholder_catering_description'
            )
          "
          @input="updateServiceField('description', $event)"
        />
        <div class="manage-inventory-form__availability">
          <div class="space-count-info">
            <span>{{
              service.is_venue
                ? $t('inventory_management.modal.venue_level_service')
                : $t('inventory_management.modal.space_level_service')
            }}</span>
          </div>
          <div v-if="service.is_space">
            <ListDropdown>
              <template #header>
                <ListItem
                  v-if="spaces && spaces.length"
                  :title="$t('inventory_management.modal.selector_label')"
                />
              </template>

              <template #items>
                <SpaceCard
                  v-for="space in spaces"
                  :key="space.spaceReference"
                  :space="space"
                  :value="availability[space.spaceId]"
                  @input="updateAvailability"
                />
              </template>
            </ListDropdown>
            <div class="error-message">{{ getError('selectSpace') }}</div>
          </div>
        </div>
        <FormVerticalRadio
          v-if="service.is_inventory_allowed"
          :value="service.selectedLimitOption"
          :form="service"
          :limit="'max_inventory'"
          :title="
            $t(
              'onboarding.venue.facilities.label_manage_inventory_title'
            )
          "
          :first-label="
            $t(
              'onboarding.venue.facilities.label_manage_inventory_first'
            )
          "
          :second-label="
            $t(
              'onboarding.venue.facilities.label_manage_inventory_second'
            )
          "
          :limit-placeholder="'items'"
          :has-incremented-input="true"
          @input="updateServiceField('is_inventory_enabled', $event)"
          @updatedLimit="val => (service.max_inventory = val)"
        />
        <div class="manage-inventory-form__buttons">
          <div class="is-mandatory-service-button-content">
            <WMButton
              v-if="isMandatoryServiceFeatureEnabled"
              data-gtm="manage_is_mandatory_service_activation_button"
              clear
              small
              :class="['accent', isMandatory ? 'available' : 'disabled']"
              :icon-class-name="`fa-solid fa-${
                isMandatory ? 'ban' : 'check'
              } fa-sm`"
              @click.prevent="isMandatory = !isMandatory"
            >
              <span style="margin-left: 5px">
                {{
                  $t(
                    `inventory_management.modal.make_${
                      isMandatory ? 'not_required' : 'required'
                    }_button_label`
                  )
                }}
              </span>
            </WMButton>
            <div style="margin-left: 15px">
              <Popover :offset="[135, -50]">
                <div><i class="fa-solid fa-circle-question fa-sm" /></div>
                <div slot="content" class="popover-content">
                  {{
                    $t(
                      'inventory_management.modal.popover_required_service_description'
                    )
                  }}
                </div>
              </Popover>
            </div>
          </div>
          <WMButton
            data-gtm="manage_inventory_service_activation_button"
            clear
            small
            :class="['accent', enabled ? 'available' : 'disabled']"
            :icon-class-name="`fa-solid fa-${enabled ? 'ban' : 'check'} fa-sm`"
            @click.prevent="updateStatus"
          >
            <span style="margin-left: 5px">
              {{
                $t(
                  `inventory_management.modal.${
                    enabled ? 'available' : 'disabled'
                  }_button_label`
                )
              }}
            </span>
          </WMButton>
        </div>
      </div>
      <div class="submit-button">
        <WMButton
          straight
          ghost
          class="selector"
          icon-class-name="fa-solid fa-check fa-lg"
        >
          <span style="margin-left: 5px">{{
            $t('inventory_management.modal.apply_button_label')
          }}</span>
        </WMButton>
      </div>
    </form>
  </div>
</template>

<script lang="ts">
import {
  defineComponent,
  computed,
  ref,
  watch,
  SetupContext
} from '@vue/composition-api';
import { pickBy, keys, map } from 'lodash';
import ListItem from '@/uikit/ListItem.vue';
import { VAT_RATES } from '@/shared/const';
import Toggle, { Option as ToggleOption } from '@/uikit/Toggle.vue';
import { withAuthQueryHook, withAuthMutationHook } from '@/util/hooks';
import FormVerticalRadio from '@/shared/components/form/FormVerticalRadio.vue';
import PriceInput from '@/uikit/PriceInput.vue';
import Popover from '@/components/Popover.vue';
import {
  useGetSpacesByVenueIdQuery,
  useUpdateServiceMutation,
  SpaceOrderItemType
} from '@/generated-types/graphql.types';
import SpaceCard from '@/Services/components/SpaceCard.vue';
import ListDropdown from '@/uikit/ListDropdown.vue';
import { IServiceTableRow } from '@/Services/services.types';

const getSpaces = withAuthQueryHook(useGetSpacesByVenueIdQuery);
const updateService = withAuthMutationHook(useUpdateServiceMutation);

const labelId = Number(process.env.VUE_APP_LABEL_ID);

export default defineComponent({
  components: {
    ListDropdown,
    FormVerticalRadio,
    ListItem,
    Popover,
    PriceInput,
    SpaceCard,
    Toggle,
    ToggleOption
  },
  props: {
    value: {
      type: IServiceTableRow,
      required: true
    },
    venueId: {
      type: Number,
      default: 0
    }
  },
  setup(props: any, context: SetupContext) {
    const { root, emit } = context;
    const service = ref<null | any>({
      ...props.value,
      selectedLimitOption: props.value.is_inventory_enabled ? 1 : 0
    });
    const availability = ref<null | any>([]);
    const enabled = ref<false | boolean>(props.value.is_enabled);
    const errors = ref<Array<string>>([]);
    const vatRates = computed(() => [
      {
        label: root.$i18n.t(
          'onboarding.organisation_details.select_option_vat_21'
        ),
        value: VAT_RATES.TWENTY_ONE
      },
      {
        label: root.$i18n.t(
          'onboarding.organisation_details.select_option_vat_9'
        ),
        value: VAT_RATES.NINE
      },
      {
        label: root.$i18n.t(
          'onboarding.organisation_details.select_option_vat_none'
        ),
        value: VAT_RATES.NONE
      }
    ]);
    const rate = ref<null | Number>(props.value.vat_rate);
    const isMandatoryServiceFeatureEnabled = Number(
      process.env.VUE_APP_ENABLE_MANDATORY_SERVICES
    );
    const isMandatory = ref<Boolean>(props.value.is_mandatory);

    const { result: spaces } = getSpaces(
      { venueId: props.venueId },
      {
        clientId: 'legacy',
        errorPolicy: 'all'
      }
    );

    const { mutate } = updateService();

    const updateAvailability = id => {
      availability.value[id] = !availability.value[id];
    };

    watch(
      () => spaces?.value?.viewerApiKey?.getSpacesByVenueId,
      val => {
        if (val) {
          const spacesIds = val.map(s => s?.spaceId);
          const relatedIds = props.value.related_spaces.map(s => s.space_id);
          availability.value = spacesIds.reduce(
            (acc, cur) => ({
              ...acc,
              [cur]: props.value.is_enabled ? relatedIds.includes(cur) : true
            }),
            {}
          );
        }
      },
      { immediate: true }
    );

    const spaceCount = computed(() =>
      map(keys(pickBy(availability.value)), Number)
    );

    const updateStatus = async () => {
      enabled.value = !enabled.value;
    };

    const getError = field => {
      if (errors.value.includes(field)) {
        switch (field) {
          case 'vatRate':
            return root.$i18n.t(
              'onboarding.organisation_details.errors.vat_rate_empty'
            );
          case 'selectSpace':
            return root.$i18n.t(
              'inventory_management.modal.errors.space_not_selected'
            );
        }
      }
    };

    // Updating service field value from child components
    const updateServiceField = (field: string, value: any) => {
      if (field === 'is_inventory_enabled') {
        service.value[field] = value === 1;
        return;
      }

      service.value[field] = value;
    };

    const onInput = (value: any): void => {
      rate.value = value;
    };

    const submit = async () => {
      if (
        rate?.value === null &&
        service?.value.price &&
        service.value.price > 0
      ) {
        errors.value.push('vatRate');
        return;
      }
      if (
        Object.values(availability.value).every(value => !value) &&
        enabled.value
      ) {
        errors.value.push('selectSpace');
        return;
      }
      const inventory_service = {
        price: service.value.price || 0,
        description: service.value.description,
        is_inventory_enabled: service.value.is_inventory_enabled,
        max_inventory: service.value.is_inventory_enabled
          ? service.value.max_inventory
          : 0,
        is_enabled: enabled.value,
        is_mandatory: isMandatory.value,
        vat_rate: rate.value,
        is_on_demand: true,
        order_type: service.value.venue_service_order_type
      };
      const space_ids = map(keys(pickBy(availability.value)), Number);
      const result = await mutate(
        {
          venue_id: service.value.venue_id,
          system_service_id: service.value.system_service_id,
          inventory_service,
          label_id: labelId,
          space_ids
        },
        {}
      );
      if (result) emit('submit', result);
    };

    return {
      availability,
      enabled,
      errors,
      isMandatory,
      isMandatoryServiceFeatureEnabled,
      rate,
      service,
      spaceCount,
      spaces: computed(() => spaces.value?.viewerApiKey?.getSpacesByVenueId),
      vatRates,
      SpaceOrderItemType,
      getError,
      onInput,
      submit,
      updateAvailability,
      updateStatus,
      updateServiceField
    };
  }
});
</script>
<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';
@use 'src/shared/scss/base/pages';

.manage-inventory {
  padding: 20px;

  form {
    .submit-button {
      display: flex;
      justify-content: center;
    }
  }

  .fa-circle-question {
    color: var.$blue-1;
  }

  h1 {
    display: flex;
    align-self: normal;
    padding-left: 24px;
    @include mixins.font-28px-38lh-Black;
  }

  .manage-inventory-form {
    padding: 24px;
    max-height: calc(100vh - 200px);
    overflow: auto;

    &__availability {
      margin-top: 26px;
      span {
        @include mixins.font-16px-22lh-Regular;
      }
      .space-count-info {
        margin-bottom: 10px;
      }
      .error-message {
        margin-top: 15px;
        color: var.$red-1;
      }
    }

    &__buttons {
      background-color: var.$white;
      padding-top: 28px;
      .available {
        color: var.$red-1;
      }
      .disabled {
        color: var.$blue-1;
      }
      .is-mandatory-service-button-content {
        display: flex;
        margin-bottom: 15px;
        align-items: center;
      }
    }

    &__select::v-deep {
      margin-top: 15px;
      .ui-select-dropdown {
        z-index: 1;
        .ui-select-option {
          background-color: var.$white;
          display: flex;
          align-items: center;
          justify-content: flex-start;
          padding: 12px 17px;
          cursor: pointer;
          border-bottom: var.$border-1-gray;
          @include mixins.font-18px-24lh-Regular;
        }
      }
    }

    &__toggle {
      z-index: 0;
      margin-top: 15px;
      width: 190px;
      cursor: pointer;
    }

    .service::v-deep {
      .list-item__options {
        span {
          @include mixins.font-12px-18lh-Bold-Upper;
          padding: 5px 9px;
          border-radius: 4px;
        }
      }
      &.available span {
        background-color: var.$green-3;
      }
      &.disabled span {
        background-color: var.$dark-5;
      }
    }
  }
}
.list-enter-active,
.list-leave-active {
  transition: all 1s ease;
}
.list-enter,
.list-leave-to {
  opacity: 0;
  transform: translateY(30px);
}
</style>
