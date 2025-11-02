<template>
  <div>
    <PageLoadingBar v-if="$route.params.venueId && !dataLoaded" />
    <div v-if="!$route.params.venueId || dataLoaded" class="space-facilities">
      <h1>{{ $t('space.facilities.label_header') }}</h1>
      <form class="space-facilities-form" @submit.prevent>
        <div class="internet-facility form-input">
          <div class="label">
            <div class="label">Wi-Fi</div>
          </div>
          <InfoBlock>
            {{ $t('space.facilities.label_info_wifi') }}
          </InfoBlock>
          <div class="items-form">
            <WMInput
              id="wifi"
              v-model="form.wifi"
              data-gtm="space_facilities_form_wifi_name_input"
              :inline="true"
              :required="false"
              :placeholder="
                $t('space.facilities.input_placeholder_wifi_name')
              "
              :error="form.errors('wifi')"
            />
            <WMInput
              v-model="form.wifiPassword"
              data-gtm="space_facilities_form_wifi_pass_input"
              :inline="true"
              :placeholder="
                $t(
                  'space.facilities.input_placeholder_wifi_password'
                )
              "
            />
          </div>
        </div>

        <div class="facilities-list form-input">
          <div class="form-label">
            {{ $t('space.facilities.label_facilities_header') }}
          </div>
          <FormServiceItem
            v-for="(facility, index) in form.facilities"
            :key="index"
            :item="facility"
            :locales="'filter.facility'"
            class="default-item"
            demand-toggle
            @onInput="changeSelectedStatus"
          >
            <transition name="slider">
              <div
                v-if="facility.onDemand && facility.selected"
                class="custom-form"
              >
                <PriceInput
                  v-model="facility.price"
                  :vat="facility.vat"
                  service
                  advertised
                  :max="999.99"
                />
                <div class="toggle-content">
                  <div class="order-type-label">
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
                      'space.facilities.input_placeholder_on_demand_facility_description'
                    )
                  "
                />
                <FormVerticalRadio
                  v-if="facility.inventoryAllowed"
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
            </transition>
          </FormServiceItem>
        </div>
        <WMButton
          v-if="!$route.params.spaceId"
          data-gtm="space_facilities_form_continue_button"
          :disabled="!canContinue"
          :icon-class-name="`${
            canContinue ? 'fa-solid fa-arrow-right fa-lg' : ''
          }`"
          straight
          @click="mainAction"
        >
          <span :style="`${canContinue ? 'margin-left: 5px' : ''}`">
            {{
              $t(
                canContinue
                  ? 'space.details.button_label_primary'
                  : 'space.details.button_label_primary_not_ready'
              )
            }}
          </span>
        </WMButton>
      </form>
    </div>
  </div>
</template>

<script lang="ts">
import {
  defineComponent,
  ref,
  watch,
  onMounted,
  getCurrentInstance,
  computed,
  SetupContext
} from '@vue/composition-api';
import { ROUTE_LIST_NAMES } from '@/config/router/appRoutes';
import PageLoadingBar from '@/shared/components/PageLoadingBar.vue';
import FormServiceItem from '@/shared/components/form/FormServiceItem.vue';
import FormVerticalRadio from '@/shared/components/form/FormVerticalRadio.vue';
import PriceInput from '@/uikit/PriceInput.vue';
import InfoBlock from '@/shared/components/InfoBlock.vue';
import FormSelect from '@/shared/components/form/FormSelect.vue';
import SpaceFacilitiesForm from '@/pages/vendor/space/facilities/forms/SpaceFacilitiesForm';
import { VAT_RATES, ACTIVITIES } from '@/shared/const';
import toJSON from '@/api/base/toJSON';
import getSpace from '@/api/space/getById';
import { cloneDeep, isEqual } from 'lodash';
import Popover from '@/components/Popover.vue';
import useAsyncPage, {
  UseAsyncPageReturn
} from '@/shared/composables/useAsyncPage';
import EventBus from "@/shared/services/eventBus";

const getActivityLabel = (type: string): string => {
  switch (type) {
    case ACTIVITIES.WE_MEET:
      return 'ASQ Global';
    case ACTIVITIES.WE_PRESENT:
      return 'We Present';
    case ACTIVITIES.WE_TRAIN:
      return 'We Train';
    case ACTIVITIES.WE_CELEBRATE:
      return 'We Celebrate';
    default:
      return '';
  }
};

export default defineComponent({
  components: {
    InfoBlock,
    FormSelect,
    FormServiceItem,
    FormVerticalRadio,
    PageLoadingBar,
    Popover,
    PriceInput
  },
  props: {
    revert: {
      type: Boolean,
      default: false
    },
    onSave: {
      type: Boolean,
      default: false
    }
  },
  setup(props: any, context: SetupContext) {
    const { root, emit } = context;
    const errors = ref<any>([]);
    const form = ref<any>(new SpaceFacilitiesForm());
    const formLoaded = ref<any>({});
    const instance = getCurrentInstance();
    const loaded = ref<boolean>(false);
    const saving = ref<boolean>(false);

    const spaceServices = computed(
      () => globalThis.$store.getters['$_vendor/spaceServices']
    );

    const canContinue = computed(() => {
      if (saving.value) {
        checkErrors();
        return !errors.value.length;
      }
      return true;
    });

    const vatRates = computed(() => {
      return [
        {
          label: globalThis.$i18n.t(
            'onboarding.organisation_details.select_option_vat_21'
          ),
          value: VAT_RATES.TWENTY_ONE
        },
        {
          label: globalThis.$i18n.t(
            'onboarding.organisation_details.select_option_vat_9'
          ),
          value: VAT_RATES.NINE
        },
        {
          label: globalThis.$i18n.t(
            'onboarding.organisation_details.select_option_vat_none'
          ),
          value: VAT_RATES.NONE
        }
      ];
    });

    watch(
      () => spaceServices.value,
      value => {
        if (value) {
          form.value.loadFromModel(spaceServices.value);
        }
      },
      { immediate: true }
    );

    const { dataLoaded, callAPIAction }: UseAsyncPageReturn = useAsyncPage();

    const updateFacilityLimit = (facility, val) => {
      facility.inventoryEnabled = val === 1;
    };

    watch(
      () => form.value.facilities,
      () => {
        if (dataLoaded.value) {
          if (!loaded.value) {
            formLoaded.value = cloneDeep(form.value);
          }
          loaded.value = true;
        }
      },
      { deep: true, immediate: true }
    );

    watch(
      () => [form.value.facilities, form.value.wifi, form.value.wifiPassword],
      () => {
        if (!formLoaded.value) return;
        if (
          form.value.wifi !== formLoaded.value.wifi ||
          form.value.wifiPassword !== formLoaded.value.wifiPassword
        ) {
          emit('updateSpaceDetails', {
            data: {
              wifiName: form.value.wifi,
              wifiCode: form.value.wifiPassword
            }
          });
        }
        if (
          formLoaded.value.facilities &&
          !isEqual(form.value.facilities, formLoaded.value.facilities)
        ) {
          emit('settingsChanged', {
            page: 'facilities',
            data: [...form.value.facilities],
            prevData: [...formLoaded.value.facilities]
          });
        }
        if (
          form.value.wifi === formLoaded.value.wifi &&
          form.value.wifiPassword === formLoaded.value.wifiPassword &&
          isEqual(form.value.facilities, formLoaded.value.facilities)
        ) {
          emit('noChanges');
        }
      },
      { immediate: true, deep: true }
    );

    const refetch = async (): void => {
      formLoaded.value = {};
      await callAPIAction(
        '$_vendor/loadSpaceServices',
        root.$route.params
      ).then(() => {
        formLoaded.value = cloneDeep(form.value);
        emit('noChanges');
      });
    };

    watch(
      () => props.revert,
      () => {
        if (props.revert) {
          form.value = cloneDeep(formLoaded.value);
          refetch();
        }
      },
      { immediate: true }
    );

    watch(
      () => props.onSave,
      () => {
        if (props.onSave) {
          refetch();
        }
      },
      { immediate: true }
    );

    const checkErrors = () => {
      errors.value = [];
      form.value.validate(instance);
      Object.keys(form.value).forEach(key => {
        const err = form.value.errors(key);
        if (err) {
          errors.value.push(key);
        }
      });
      // Service VAT rate validation
      const selectedServices = form.value.facilities.filter(
        service => service.selected && service.onDemand
      );
      selectedServices.forEach(el => {
        if (el.vat === null && el.price && el.price > 0) {
          errors.value.push(`vatRate-${el.id}`);
        }
      });
      if (errors.value.length) {
        root.$scrollTo(`#${errors.value[0]}`, 1500, { offset: -200 });
      }
      return errors.value;
    };

    const getVatError = facility => {
      if (errors.value.includes(`vatRate-${facility.id}`)) {
        return globalThis.$i18n.t(
          'onboarding.organisation_details.errors.vat_rate_empty'
        );
      }
    };

    const mainAction = async () => {
      saving.value = true;
      checkErrors();
      if (!errors.value.length) {
        globalThis.$store.commit('$_vendor/SET_SPACE_FACILITIES', form.value);
        globalThis.$router.push({
          name: ROUTE_LIST_NAMES.ONBOARDING.SPACE.PRICING
        });
      }
    };

    watch(
      () => form.value,
      () => {
        if (
          root.$route.params.spaceId ||
          (!form.value.wifi &&
            !form.value.wifiPassword &&
            form.value.facilities.every(facility => !facility.checked))
        )
          return;
        globalThis.$store.commit('$_vendor/SET_SPACE_FACILITIES', form.value);
      },
      { deep: true, immediate: true }
    );

    onMounted(async () => {
      const { spaceId, venueId } = root.$route.params;
      await callAPIAction('$_vendor/loadSpaceFromStorage');
      await callAPIAction('$_vendor/loadSpaceServices', root.$route.params);
      form.value.venueId = venueId;

      if (spaceId) {
        const space = await toJSON(getSpace(spaceId));
        form.value.mandatoryConfirm = true;
        form.value.wifi = space.wifi_name;
        form.value.wifiPassword = space.wifi_code;
        formLoaded.value = cloneDeep(form.value);
      }
    });

    const changeSelectedStatus = (selected, id) => {
      const facility = form.value.facilities.find(el => el.id === id);
      facility.selected = selected;
    };

    return {
      canContinue,
      dataLoaded,
      form,
      loaded,
      vatRates,
      changeSelectedStatus,
      checkErrors,
      getActivityLabel,
      getVatError,
      mainAction,
      updateFacilityLimit
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';
@use 'src/shared/scss/base/pages';

.space-facilities {
  .fa-circle-question {
    color: var.$blue-1;
  }

  .items-form {
    display: flex;
    margin-bottom: 23px;

    .form-input {
      margin-right: 32px;

      &:last-child {
        margin-right: 0;
      }
    }
  }
  .label {
    display: flex;
    align-items: center;
    justify-content: flex-start;
    padding: 16px 0;
    @include mixins.font-18px-24lh-Medium;

    .icon {
      margin-right: 13px;
    }
  }
  h1 {
    margin-bottom: 20px;
    @include mixins.font-28px-38lh-Black;
  }
  &-form {
    .form-input {
      margin-bottom: 20px;
    }
    .selected-activities {
      .activity-item {
        border: var.$border-1-gray;
        border-radius: 4px;
        height: 27px;
        padding: 0 13px;
        @include mixins.flex-center;
        @include mixins.font-14px-20lh-Medium;
        display: inline-flex;
        margin-right: 12px;
      }
    }
    .facilities-list {
      .form-label {
        white-space: pre-line;
      }
      .default-item::v-deep {
        .checkbox-item {
          border-bottom-color: var.$dark-8;
        }
        .custom-form {
          display: flex;
          flex-direction: column;
          padding-top: 10px;
          .form-input {
            margin-bottom: 0;
          }
        }
      }
    }
  }
  .slider {
    &-enter,
    &-leave-to {
      transform: translateX(-10px);
      opacity: 0;
    }
    &-enter-active,
    &-leave-active {
      transition: all 0.15s ease-in-out;
    }
  }
}
</style>
