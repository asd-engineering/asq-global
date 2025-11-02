<template>
  <div>
    <div class="venue-facilities page-details">
      <h1>{{ $t('onboarding.venue.facilities.label_header') }}</h1>
      <form @submit.prevent>
        <div class="present-facilities form-input">
          <div class="form-label">
            {{ $t('onboarding.venue.facilities.label_on_facilities_header') }}
          </div>
          <FormServiceItem
            v-for="(facility, index) in form.presentFacilities"
            :key="index"
            :item="facility"
            :locales="'filter.facility'"
            class="default-item"
          >
            <div
              v-if="facility.selected && facility.expectQuantity"
              class="custom-form"
            >
              {{ $t('space.facilities.default_facilities_limit_management') }}
            </div>
          </FormServiceItem>
        </div>
        <div class="on-demand-facilities form-input">
          <div class="form-label">
            {{
              $t(
                'onboarding.venue.facilities.label_on_demand_facilities_header'
              )
            }}
          </div>
          <InfoBlock>
            {{
              $t('onboarding.venue.facilities.label_info_on_demand_facilities')
            }}
          </InfoBlock>
          <FormServiceItem
            v-for="(facility, index) in form.onDemandFacilities"
            :key="index"
            :item="facility"
            :locales="'filter.facility'"
            class="demand-item"
          >
            <div v-if="facility.selected" class="custom-form">
              <PriceInput
                v-model="facility.price"
                :vat="facility.vat"
                service
                advertised
                :max="999.99"
              />
              <div class="toggle-content">
                <Toggle
                  v-if="facility.orderType === orderType.PerItemOrPerHour"
                  v-model="facility.venueServiceOrderType"
                  class="facility-toggle"
                >
                  <Option
                    :label="
                      $t(
                        'onboarding.venue.facilities.button_label_each'
                      )
                    "
                    value="PER_ITEM"
                  />
                  <Option
                    :label="
                      $t(
                        'onboarding.venue.facilities.button_label_hour'
                      )
                    "
                    value="PER_HOUR"
                  />
                </Toggle>
                <div v-else class="order-type-label">
                  {{
                    $t(
                      `filter.facility.order_type.${facility.orderType.toLowerCase()}`
                    ).toUpperCase()
                  }}
                </div>
                <div style="margin: 15px 0 0 15px">
                  <Popover :offset="[135, -50]">
                    <div><i class="fa-solid fa-circle-question fa-xs" /></div>
                    <div slot="content" class="popover-content">
                      {{
                        $t(
                          `inventory_management.modal.order_type.${facility.orderType.toLowerCase()}.description`
                        )
                      }}
                    </div>
                  </Popover>
                </div>
              </div>
              <FormSelect
                :id="`vatRate-${facility.id}`"
                v-model.trim="facility.vat"
                :placeholder="
                  $t(
                    'onboarding.organisation_details.input_placeholder_vat_rate'
                  )
                "
                :options="vatRates"
                :error="getVatError(facility)"
                inline
                required
              />
              <WMInput
                v-model="facility.description"
                :inline="true"
                :placeholder="
                  $t(
                    'onboarding.venue.facilities.input_placeholder_on_demand_facility_description'
                  )
                "
              />
              <FormVerticalRadio
                v-model="facility.selectedLimitOption"
                :form="facility"
                :limit="'maxInventory'"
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
                :has-incremented-input="true"
                @input="updateFacilityLimit(facility, $event)"
                @updatedLimit="val => (facility.maxInventory = val)"
              />
            </div>
          </FormServiceItem>
        </div>
        <WMButton
          v-if="!$route.params.venueId"
          data-gtm="venue_facilities_form_continue_button"
          icon-class-name="fa-solid fa-arrow-right fa-lg"
          straight
          @click="mainAction"
        >
          <span style="margin-left: 5px">{{
            $t('onboarding.venue.facilities.button_label_primary')
          }}</span>
        </WMButton>
      </form>
    </div>
    <SaveFooter
      :disabled="isSaving"
      :on-revert="onRevert"
      :on-save="onSaveChanges"
      :on-close="cancelInformingVenueUpdated"
      :is-changed="hasChanges"
      :is-saved="isChangesSaved"
      :page="'venue'"
    />
  </div>
</template>

<script lang="ts">
import {
  defineComponent,
  ref,
  computed,
  watch,
  onMounted,
  SetupContext
} from '@vue/composition-api';
import { cloneDeep, isEmpty } from 'lodash';
import FormServiceItem from '@/shared/components/form/FormServiceItem.vue';
import PriceInput from '@/uikit/PriceInput.vue';
import InfoBlock from '@/shared/components/InfoBlock.vue';
import FormVerticalRadio from '@/shared/components/form/FormVerticalRadio.vue';
import FormSelect from '@/shared/components/form/FormSelect.vue';
import VenueFacilitiesForm from '@/pages/vendor/venue/facilities/forms/VenueFacilitiesForm';
import { ROUTE_LIST_NAMES } from '@/config/router/appRoutes';
import { VAT_RATES } from '@/shared/const';
import { debounce, servicesInOperationOrder } from '@/util/utils';
import getServices from '@/api/venue/getServices';
import toJSON from '@/api/base/toJSON';
import saveServices from '@/api/venue/patchServices';
import addServices from '@/api/venue/postServices';
import ServiceModel from '@/shared/models/common/ServiceModel';
import SaveFooter from '@/pages/profile/components/SaveFooter.vue';
import Popover from '@/components/Popover.vue';
import Toggle, { Option } from '@/uikit/Toggle.vue';
import EventBus from '@/shared/services/eventBus';
import { SpaceOrderItemType } from '@/generated-types/graphql.types';

export default defineComponent({
  components: {
    FormSelect,
    FormServiceItem,
    FormVerticalRadio,
    InfoBlock,
    Option,
    Popover,
    PriceInput,
    SaveFooter,
    Toggle
  },
  props: {
    venue: {
      type: Object,
      default: () => {}
    }
  },
  setup(_: any, context: SetupContext) {
    const { root, emit } = context;
    const form = ref<VenueFacilitiesForm>(new VenueFacilitiesForm());
    const loadedForm = ref<any>({});
    const errors = ref<string[]>([]);
    const isSaving = ref<boolean>(false);
    const isInformingVenueUpdated = ref<boolean>(false);

    const spaceDetails = computed(
      () => globalThis.$store.getters['$_vendor/spaceDetails']
    );
    const venueFacilities = computed(
      () => globalThis.$store.getters['$_vendor/venueFacilities']
    );
    const venueServices = computed(
      () => globalThis.$store.getters['$_vendor/venueServices']
    );

    const vatRates = computed(() => {
      return [
        {
          label: root.$i18n.t(
            'onboarding.venue.facilities.select_option_vat_21'
          ),
          value: VAT_RATES.TWENTY_ONE
        },
        {
          label: root.$t('onboarding.venue.facilities.select_option_vat_9'),
          value: VAT_RATES.NINE
        },
        {
          label: root.$t('onboarding.venue.facilities.select_option_vat_none'),
          value: VAT_RATES.NONE
        }
      ];
    });

    const isSettingsChanged = computed(() => {
      if (!isEmpty(loadedForm.value)) {
        const _form = {
          ...form.value,
          presentFacilities:
            form.value.presentFacilities === undefined
              ? undefined
              : form.value.presentFacilities.filter(item => item.selected),
          onDemandFacilities:
            form.value.onDemandFacilities === undefined
              ? undefined
              : form.value.onDemandFacilities.filter(item => item.selected)
        };
        const _loadedForm = {
          ...loadedForm.value,
          presentFacilities:
            loadedForm.value.presentFacilities === undefined
              ? undefined
              : loadedForm.value.presentFacilities.filter(
                  item => item.selected
                ),
          onDemandFacilities:
            loadedForm.value.onDemandFacilities === undefined
              ? undefined
              : loadedForm.value.onDemandFacilities.filter(
                  item => item.selected
                )
        };
        return JSON.stringify(_form) !== JSON.stringify(_loadedForm);
      }
      return false;
    });

    watch(
      () => venueFacilities.value,
      () => {
        if (!venueServices.value.facilities) {
          form.value.loadFromModel(venueFacilities.value);
        } else {
          form.value.loadFromModel(venueServices.value.facilities);
        }
      },
      { immediate: true }
    );

    const saveDataToLocalStorage = (): void => {
      if (!(root as any).$route.params.venueId) {
        globalThis.$store.commit('$_vendor/SET_VENUE_SERVICES', {
          model: 'facilities',
          data: { ...form.value, completed: true }
        });
      }
      emit('settingsChanged', true);
    };

    watch(
      () => form.value,
      () => {
        const services = [
          ...form.value.onDemandFacilities,
          ...form.value.presentFacilities
        ];
        services.forEach((service: ServiceModel) => {
          if (service.maxInventory > 0) {
            service.selectedLimitOption = 1;
          }
        });
        const isServiceChecked = services.some(e => e.selected);
        if (isServiceChecked) debounce(saveDataToLocalStorage(), 500);
      },
      { deep: true, immediate: true }
    );

    const updateFacilities = (services): void => {
      function updateService(arr) {
        return arr.map(f => {
          const item = services.find(i => i.system_service_id === f.id);
          if (item) {
            const model = new ServiceModel();
            model.loadFromAPI(item);
            model.selected = true;
            return model;
          }
          return f;
        });
      }
      form.value.presentFacilities = updateService(
        form.value.presentFacilities
      );
      form.value.onDemandFacilities = updateService(
        form.value.onDemandFacilities
      );
    };

    const loadFacilities = async () => {
      const services = await toJSON(
        getServices((root as any).$route.params.venueId)
      );

      updateFacilities(services);
    };

    const hasChanges = (): boolean => {
      return (root as any).$route.params.venueId && isSettingsChanged.value;
    };

    const isChangesSaved = (): boolean => {
      return !hasChanges() && isInformingVenueUpdated.value;
    };

    const startInformingVenueUpdated = (): void => {
      isInformingVenueUpdated.value = true;
    };

    const cancelInformingVenueUpdated = (): void => {
      isInformingVenueUpdated.value = false;
    };

    const onRevert = (): void => {
      form.value = cloneDeep(loadedForm.value);
    };

    const checkErrors = (): string[] => {
      errors.value = [];
      // Service VAT rate validation
      const selectedServices = form.value.onDemandFacilities.filter(
        service => service.selected
      );
      selectedServices.forEach(el => {
        if (el.vat === null && el.price && el.price > 0) {
          errors.value.push(`vatRate-${el.id}`);
        }
      });
      if (errors.value.length > 0) {
        root.$scrollTo(`#${errors.value[0]}`, 1500, { offset: -150 });
      }
      return errors.value;
    };

    const getVatError = facility => {
      if (errors.value.includes(`vatRate-${facility.id}`)) {
        return root.$t('onboarding.organisation_details.errors.vat_rate_empty');
      }
    };

    const saveChanges = async () => {
      function generateServiceItems(arr) {
        return arr
          .filter(s => s.selected)
          .map(s => (s.price ? s : { ...s, price: 0 }))
          .map(s => new ServiceModel(s).buildSendData());
      }
      const newFacilities = [
        ...form.value.onDemandFacilities,
        ...form.value.presentFacilities
      ];
      const oldFacilities = [
        ...loadedForm.value.onDemandFacilities,
        ...loadedForm.value.presentFacilities
      ];
      const newFacilitiesData = generateServiceItems(newFacilities);
      const oldFacilitiesData = generateServiceItems(oldFacilities);
      const { addedServices, changedServices, removedIds } =
        servicesInOperationOrder(oldFacilitiesData, newFacilitiesData);

      const requestBody = {
        venue_services: changedServices,
        venue_services_to_delete_ids: removedIds
      };
      await saveServices({ body: JSON.stringify(requestBody) });

      if (addedServices.length) {
        const requestBody = {
          venue_id: (root as any).$route.params.venueId,
          venue_services: addedServices
        };
        const response = await addServices({
          body: JSON.stringify(requestBody)
        });
        if (response.status === 201) {
          const services = await response.json();
          updateFacilities(services);
        }
      }
    };

    const onSaveChanges = () => {
      checkErrors();
      if (errors.value.length > 0) return;
      saveChanges()
        .then(() => {
          loadedForm.value = cloneDeep(form.value);
          startInformingVenueUpdated();
        })
        .catch(cancelInformingVenueUpdated);
    };

    const mainAction = async () => {
      checkErrors();
      if (errors.value.length > 0) return;
      globalThis.$store.commit('$_vendor/SET_VENUE_SERVICES', {
        model: 'facilities',
        data: { ...form.value, completed: true }
      });
      EventBus.$emit('updateWizardStep');
      globalThis.$router.push({
        name: ROUTE_LIST_NAMES.ONBOARDING.VENUE.CATERING,
        params: { venueId: (root as any).$route.params.venueId }
      });
    };

    const updateFacilityLimit = (facility: any, val: number) => {
      facility.inventoryEnabled = val === 1;
    };

    onMounted(() => {
      form.value.loadFromModel(
        venueServices.value.facilities || venueFacilities.value
      );
      if ((root as any).$route.params.venueId) {
        loadFacilities().then(() => {
          loadedForm.value = cloneDeep(form.value);
          loadedForm.value.onDemandFacilities =
            loadedForm.value.onDemandFacilities.map(facility => {
              return {
                ...facility,
                inventoryEnabled: facility.maxInventory > 0
              };
            });
        });
      }
    });

    return {
      errors,
      form,
      isInformingVenueUpdated,
      isSaving,
      isSettingsChanged,
      loadedForm,
      orderType: SpaceOrderItemType,
      spaceDetails,
      vatRates,
      venueFacilities,
      venueServices,
      cancelInformingVenueUpdated,
      checkErrors,
      getVatError,
      hasChanges,
      isChangesSaved,
      mainAction,
      onRevert,
      onSaveChanges,
      saveChanges,
      startInformingVenueUpdated,
      updateFacilityLimit
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';
@use 'src/shared/scss/base/pages';

.venue-facilities {
  .fa-circle-question {
    color: var.$blue-1;
  }

  .present-facilities {
    .default-item {
      .custom-form {
        display: flex;
        flex-direction: column;
        color: var.$dark-3;
        padding-top: 10px;
      }
    }
  }
  .on-demand-facilities {
    margin-top: 28px;

    .facility-toggle {
      z-index: 0;
      margin-top: 15px;
      width: 190px;
      cursor: pointer;
    }

    .form-label {
      margin-bottom: 10px;
    }
  }
}
</style>
