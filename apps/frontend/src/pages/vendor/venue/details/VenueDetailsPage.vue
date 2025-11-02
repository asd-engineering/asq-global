<template>
  <div>
    <div class="page-details">
      <h1>{{ $t('onboarding.venue.details.label_header') }}</h1>
      <form class="venue-form" @submit.prevent>
        <InputHeader
          :title="$t('onboarding.venue.details.input_label_venue_name')"
          required
        />
        <WMInput
          id="name"
          v-model="form.name"
          data-gtm="venue_details_form_venue_name_input"
          :max-length="100"
          :inline="true"
          :placeholder="
            $t(
              'onboarding.venue.details.input_placeholder_venue_name'
            )
          "
          :error="form.errors('name')"
        />
        <InputHeader
          :title="$t('onboarding.venue.details.input_label_venue_about')"
          is-title-html
          required
        />
        <FormTextarea
          id="description"
          v-model="form.description"
          data-gtm="venue_details_form_venue_description_input"
          :inline="true"
          :rows="8"
          :placeholder="
            $t(
              'onboarding.venue.details.input_placeholder_venue_about'
            )
          "
          :error="form.errors('description')"
        />
        <FormTextarea
          id="venueRules"
          v-model="form.venueRules"
          data-gtm="venue_details_form_venue_rules_input"
          :inline="true"
          :label="
            $t('onboarding.venue.details.input_label_venue_rules')
          "
          :placeholder="
            $t(
              'onboarding.venue.details.input_placeholder_venue_rules'
            )
          "
          :error="form.errors('venueRules')"
        />
        <AddressAutocomplete
          id="placeID"
          :form="form"
          data-gtm="venue_details_form_venue_address_input"
          entity="venue"
          @clear="() => (form.placeID = '')"
          @setAddress="setupAddress"
        />
        <WMInput
          v-if="form.placeID"
          v-model="form.additionalAddress"
          data-gtm="venue_details_form_venue_additional_address_input"
          :inline="true"
          :placeholder="
            $t(
              'onboarding.venue.details.input_placeholder_venue_additional_information'
            )
          "
        />
        <div class="checkbox-group form-input">
          <InputHeader
            :title="
              $t('onboarding.venue.details.checkbox_group_label_features')
            "
          />
          <FormCheckbox
            v-for="(val, key) in venueFeatures"
            :key="key"
            v-model="form.features[val.feature_id]"
            :inline="true"
            :icon-classes="[`fa-solid fa-${val.icon_name} fa-xs`]"
            :label="
              $t(
                `onboarding.venue.details.checkbox_label_${val.feature_name}`
              )
            "
          />
        </div>
        <div id="images" class="photo-selector">
          <InputHeader
            :title="$t('onboarding.venue.details.label_photo_selector')"
            required
          />
          <div class="info">
            {{ $t('onboarding.venue.details.label_photo_selector_info') }}
          </div>
          <MultiplePhotoSelector
            v-model="form.images"
            :entity-type="'VENUE'"
            :on-loaded="onImagesLoaded"
            :is-should-reset="isImagesShouldReset"
            :error="form.errors('images')"
            :main-button-label="
              $t(
                'onboarding.venue.details.button_label_select_photos'
              )
            "
          />
        </div>
        <div id="workingTime" class="checkbox-group form-input">
          <InputHeader
            :title="
              $t('onboarding.venue.details.checkbox_group_label_bookable_days')
            "
            required
          />
          <FormTimeTableCheckbox
            v-for="dayName in dayNames"
            :key="dayName"
            v-model="form.workingTime"
            :inline="true"
            :day="dayName"
            @click="setInitialTime"
          />
          <div class="error-message">
            {{ form.errors('workingTime') }}
          </div>
          <div
            v-if="Object.keys(filteredDays).length !== 0"
            class="working-hours form-input"
          >
            <InputHeader
              :title="
                $t(
                  'onboarding.venue.details.checkbox_group_label_bookable_hours.title'
                )
              "
              required
            />
            <p class="working-hours-info">
              {{
                $t('components.form_time_table_checkbox.errors.open_hours_less')
              }}
            </p>
            <Tabs
              :tabs="[
                {
                  title: $t(
                    'onboarding.venue.details.checkbox_group_label_bookable_hours.all_days_label'
                  )
                },
                {
                  title: $t(
                    'onboarding.venue.details.checkbox_group_label_bookable_hours.for_individual_days_label'
                  )
                }
              ]"
              :current-tab="currentNavigationCoTab"
              @onTab="currentNavigationCoTab = $event"
            >
              <template #tab-content-0>
                <SelectorPopup
                  :open="workingHoursForAllDays.open"
                  :close="workingHoursForAllDays.close"
                  @changeWorkingHours="handleChangeHoursForAllDays"
                />
              </template>

              <template #tab-content-1>
                <transition-group name="list">
                  <SelectorPopup
                    v-for="(data, day) in filteredDays"
                    :key="`key_${day}`"
                    class="working-time-all-days"
                    :open="data[0].open"
                    :close="data[0].close"
                    :day="day"
                    @changeWorkingHours="handleChangeWorkingHours"
                  />
                </transition-group>
              </template>
            </Tabs>
          </div>
        </div>
        <div class="contact">
          <WMInput
            id="contactName"
            v-model="form.contactName"
            data-gtm="venue_details_form_contact_name_input"
            :max-length="80"
            :required="true"
            :autofill="'false'"
            :inline="true"
            :placeholder="
              $t(
                'onboarding.venue.details.input_placeholder_contact_name'
              )
            "
            :label="
              $t('onboarding.venue.details.input_label_contact_name')
            "
            :error="form.errors('contactName')"
          />
          <PhoneNumber
            id="contactPhone"
            v-model="form.contactPhone"
            data-gtm="venue_details_form_contact_phone_input"
            :placeholder="
              $t(
                'onboarding.venue.details.input_placeholder_contact_phone'
              )
            "
            :inline="true"
            :error="form.errors('contactPhone')"
            :validate="isPhoneShouldValidating"
            :autofocused="false"
            @validated="phoneValidated"
          />
          <WMInput
            id="contactEmail"
            v-model="form.contactEmail"
            data-gtm="venue_details_form_contact_email_input"
            :inline="true"
            :placeholder="
              $t(
                'onboarding.venue.details.input_placeholder_contact_email'
              )
            "
            :error="form.errors('contactEmail')"
          />
        </div>
        <div v-if="form._generalError" class="error-message">
          {{ form._generalError }}
        </div>
        <WMButton
          v-if="!hasVenue"
          data-gtm="venue_details_form_continue_button"
          icon-class-name="fa-solid fa-arrow-right fa-lg"
          straight
          :disabled="!canContinue"
          @click="mainAction"
        >
          <span style="margin-left: 5px">
            {{
              $t(
                canContinue
                  ? 'onboarding.venue.details.button_label_primary'
                  : 'onboarding.venue.details.button_label_primary_disabled'
              )
            }}
          </span>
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
    <span v-if="isSettingsChanged" />
  </div>
</template>

<script lang="ts">
import {
  defineComponent,
  ref,
  computed,
  watch,
  onMounted,
  set,
  SetupContext
} from '@vue/composition-api';
import { cloneDeep, isEmpty, isEqual } from 'lodash';
import FormTextarea from '@/shared/components/form/FormTextarea.vue';
import FormCheckbox from '@/shared/components/form/FormCheckbox.vue';
import FormTimeTableCheckbox from '@/shared/components/form/time-table-checkbox/FormTimeTableCheckbox.vue';
import MultiplePhotoSelector from '@/shared/components/multiple-photo-selector/MultiplePhotoSelector.vue';
import SaveFooter from '@/pages/profile/components/SaveFooter.vue';
import {
  debounce,
  transformWorkingTime,
  checkRemovedAndNewFeatures
} from '@/util/utils';
import VenueDetailsForm from '@/pages/vendor/venue/details/forms/VenueDetailsForm';
import { DAY_NAMES } from '@/shared/const';
import { ROUTE_LIST_NAMES } from '@/config/router/appRoutes';
import saveVenue from '@/api/venue/patch';
import updateImageList from '@/api/image/patch';
import getFeatures from '@/api/venue/getFeatures';
import removeFeatures from '@/api/venue/patchFeatures';
import saveFeatures from '@/api/venue/postFeatures';
import toJSON from '@/api/base/toJSON';
import PhoneNumber from '@/uikit/PhoneNumber';
import EventBus from '@/shared/services/eventBus';
import AddressAutocomplete from '@/components/AddressAutocomplete.vue';
import InputHeader from '@/components/InputHeader.vue';
import Tabs from '@/components/Tabs.vue';
import SelectorPopup from '@/shared/components/form/time-table-checkbox/SelectorPopup.vue';
import { Nullable } from '@/typings/global';

export default defineComponent({
  components: {
    AddressAutocomplete,
    FormCheckbox,
    FormTextarea,
    FormTimeTableCheckbox,
    InputHeader,
    MultiplePhotoSelector,
    PhoneNumber,
    SaveFooter,
    SelectorPopup,
    Tabs
  },
  props: {
    venue: {
      type: Object,
      default: () => {}
    }
  },
  setup(props: any, context: SetupContext) {
    const { root, emit } = context;
    const form = ref<any>(new VenueDetailsForm());
    const loadedForm = ref<any>({});
    const venueId = ref<number>(0);
    const isSaving = ref<boolean>(false);
    const hasVenue = ref<boolean>(false);
    const errors = ref<string[]>([]);
    const isInformingVenueUpdated = ref<boolean>(false);
    const isImagesShouldReset = ref<boolean>(false);
    const isPhoneShouldValidating = ref<boolean>(false);

    const venueDetails = computed(
      () => globalThis.$store.getters['$_vendor/venueDetails']
    );
    const venueFeatures = computed(
      () => globalThis.$store.getters['$_vendor/venueFeatures']
    );
    const canContinue = computed(() => {
      const keys = form.value.requiredFields();
      const filled = Object.keys(form.value).filter(key => {
        if (key === 'images') return form.value.images.length < 3;
        if (key === 'contactPhone')
          return !form.value.contactPhone.formatted_number;
        if (key === 'workingTime') {
          return !Object.values(form.value.workingTime).some(day => day.length);
        }
        return (
          keys.includes(key) &&
          (Array.isArray(form.value[key])
            ? !form.value[key].length
            : !form.value[key])
        )}
      )
      return filled.length === 0;
    });

    const saveDataToLocalStorage = debounce(data => {
      globalThis.$store.commit('$_vendor/SET_VENUE_DETAILS', data);
    }, 500);

    const isSettingsChanged = computed(() => {
      if (!isEmpty(loadedForm.value)) {
        const isChanged =
          JSON.stringify(form.value) !== JSON.stringify(loadedForm.value);
        emit('settingsChanged', isChanged);
        if (isChanged && !form.value.id) {
          saveDataToLocalStorage({
            ...form.value,
            completed: canContinue.value
          });
        }
        return isChanged;
      }
      return false;
    });

    watch(
      () => venueFeatures.value,
      () => {
        if (venueFeatures.value) {
          venueFeatures.value.forEach(feature => {
            set(form.value.features, feature.feature_id, false);
          });
          loadedForm.value = cloneDeep(form.value);
        }
      },
      { immediate: true }
    );

    const loadFeatures = async venue => {
      const selectedFeatures = await toJSON(getFeatures(venue.id));
      selectedFeatures.forEach(feature => {
        set(form.value.features, feature.feature_id, true);
      });
    };

    const loadVenue = async () => {
      const currentVenue = props.venue;
      if (currentVenue) {
        hasVenue.value = true;
        venueId.value = currentVenue.id;

        form.value.loadFromModel(currentVenue, /*except*/ ['features']);

        await loadFeatures(currentVenue);
      } else {
        form.value.loadFromModel(venueDetails.value);
      }

      delete form.value.isActive; // TODO: check this line
    };

    const setupAddress = (val: any): void => {
      form.value._errors.placeID = '';
      form.value.setupAddress(val.id, val.address);
    };

    const startNewVenue = (): void => {
      form.value = new VenueDetailsForm();
      loadedForm.value = cloneDeep(form.value);
    };

    const restoreVenue = (): void => {
      form.value.loadFromModel(venueDetails.value);
    };

    const hasChanges = (): boolean => {
      return hasVenue.value && isSettingsChanged.value;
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

    const onImagesLoaded = (): void => {
      isImagesShouldReset.value = false;
    };

    const onRevert = (): void => {
      form.value = cloneDeep(loadedForm.value);
      isImagesShouldReset.value = true;
    };

    const checkFormValid = (
      withAdditionalError: Nullable<string> = null
    ): boolean => {
      errors.value = [];
      form.value.validate();
      Object.keys(form.value).forEach(key => {
        const err = form.value.errors(key);
        if (err) {
          errors.value.push(key);
        }
      });

      if (withAdditionalError && !errors.value.includes(withAdditionalError)) {
        errors.value.push(withAdditionalError);
      }

      if (errors.value.length === 0) {
        return true;
      }
      root.$scrollTo(`#${errors.value[0]}`, 1500, { offset: -100 });
      return false;
    };

    const updateFeatures = async () => {
      const { removedIds, newIds } = checkRemovedAndNewFeatures(
        loadedForm.value.features,
        form.value.features
      );

      if (removedIds.length) {
        await removeFeatures({
          body: JSON.stringify({
            venue_id: venueId.value,
            feature_ids_to_delete: removedIds
          })
        });
      }

      if (newIds.length) {
        await saveFeatures({
          body: JSON.stringify({
            venue_id: venueId.value,
            feature_ids: newIds
          })
        });
      }
    };

    const updateImages = async () => {
      const oldIds = loadedForm.value.images.map(x => x.image_id || x);
      const newIds = form.value.images.map(x => x.image_id || x);
      const removedIds = oldIds.filter(x => !newIds.includes(x));

      await updateImageList('venue', venueId.value, {
        body: JSON.stringify({
          images_to_delete_ids: removedIds,
          images_ids: newIds
        })
      });
    };

    const saveChanges = async () => {
      const _venue = form.value.buildSendData();

      _venue.working_time = transformWorkingTime(_venue.working_time);

      if (!_venue.place_id) {
        delete _venue.place_id;
      }

      await updateFeatures();
      await updateImages();
      await saveVenue(venueId.value, {
        body: JSON.stringify(_venue)
      });

      loadedForm.value = cloneDeep(form.value);
    };

    const onSaveChanges = (): void => {
      cancelInformingVenueUpdated();

      if (!isEqual(form.value.contactPhone, loadedForm.value.contactPhone)) {
        // Phone number was changed => need to validate it
        isPhoneShouldValidating.value = true;
        return;
      }

      if (checkFormValid()) {
        saveChanges()
          .then(startInformingVenueUpdated)
          .catch(cancelInformingVenueUpdated);
      }
    };
    const mainAction = (): void => {
      isPhoneShouldValidating.value = true;
    };

    const continueCreation = async () => {
      globalThis.$store.commit('$_vendor/SET_VENUE_DETAILS', {
        ...form.value,
        completed: true
      });
      EventBus.$emit('updateWizardStep');
      globalThis.$router.push({
        name: ROUTE_LIST_NAMES.ONBOARDING.VENUE.FACILITIES
      });
    };

    const phoneValidated = async (isPhoneValid: boolean) => {
      isPhoneShouldValidating.value = false;

      const withContactPhoneError = isPhoneValid ? null : 'contactPhone';

      if (checkFormValid(withContactPhoneError)) {
        if (hasVenue.value) {
          saveChanges()
            .then(startInformingVenueUpdated)
            .catch(cancelInformingVenueUpdated);
        } else {
          await continueCreation();
        }
      }
    };

    watch(
      () => root.$route.params,
      () => {
        if (root.$route.params.errors) {
          form.value.loadFromModel(venueDetails.value);
          checkFormValid();
          setTimeout(() => {
            root.$scrollTo(`#${root.$route.params.errors[0].name}`, 1500, {
              offset: root.$route.params.errors[0].offset
            });
          }, 200);
        }
      },
      { immediate: true }
    );

    EventBus.$on('startNewVenue', () => {
      startNewVenue();
    });
    EventBus.$on('restoreVenue', () => {
      restoreVenue();
    });

    onMounted(() => {
      loadVenue().then(() => {
        loadedForm.value = cloneDeep(form.value);
        loadedForm.value.images = loadedForm.value.images.map(
          el => el.image_id
        );
      });
      currentNavigationCoTab.value = areWorkingHoursSame.value ? 0 : 1;
    });

    const dayNames = Object.values(DAY_NAMES);
    const currentNavigationCoTab = ref<number>(0);
    const filteredDays = computed(() => {
      const filteredObj = Object.entries(form.value.workingTime).filter(
        arr => arr[1].length
      );
      return Object.fromEntries(filteredObj);
    });

    const allWorkingHours = computed(() => Object.values(filteredDays.value));
    const areWorkingHoursSame = computed(() => {
      return allWorkingHours.value.every(
        (el, i, arr) =>
          JSON.stringify(el) === JSON.stringify(arr[arr.length - 1])
      );
    });

    const workingHoursForAllDays = computed(() => {
      // const allWorkingHours = Object.values(filteredDays.value);
      return {
        open: areWorkingHoursSame.value
          ? allWorkingHours.value[0][0].open
          : '— : —',
        close: areWorkingHoursSame.value
          ? allWorkingHours.value[0][0].close
          : '— : —'
      };
    });

    const handleChangeWorkingHours = (day, hours) => {
      form.value.workingTime[day] = [hours];
    };

    const handleChangeHoursForAllDays = (_, hours) => {
      for (const key in form.value.workingTime) {
        if (form.value.workingTime[key].length) {
          form.value.workingTime[key] = [hours];
        }
      }
    };
    const setInitialTime = (dayName, status) => {
      if (status) {
        form.value.workingTime[dayName] = [];
        return;
      }
      const time = Object.values(form.value.workingTime).find(
        val => val.length
      );
      if (loadedForm.value.workingTime[dayName].length) {
        form.value.workingTime[dayName] = loadedForm.value.workingTime[dayName];
      } else if (time) {
        form.value.workingTime[dayName] = time;
      } else {
        form.value.workingTime[dayName] = [
          {
            open: '09:00',
            close: '18:00'
          }
        ];
      }
    };

    return {
      canContinue,
      currentNavigationCoTab,
      dayNames,
      errors,
      filteredDays,
      form,
      hasVenue,
      isImagesShouldReset,
      isInformingVenueUpdated,
      isPhoneShouldValidating,
      isSaving,
      isSettingsChanged,
      loadedForm,
      venueDetails,
      venueFeatures,
      venueId,
      workingHoursForAllDays,
      DAY_NAMES,
      cancelInformingVenueUpdated,
      handleChangeWorkingHours,
      handleChangeHoursForAllDays,
      hasChanges,
      isChangesSaved,
      mainAction,
      onImagesLoaded,
      onRevert,
      onSaveChanges,
      phoneValidated,
      restoreVenue,
      saveChanges,
      setupAddress,
      startInformingVenueUpdated,
      startNewVenue,
      setInitialTime
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.working-hours {
  margin-top: 24px;
}
.working-hours-info {
  @include mixins.font-14px-20lh-Regular;
  color: var.$dark-3;
}
.list {
  &-enter,
  &-leave-to {
    transform: translateX(30px);
  }
  &-enter-active {
    transition: all 0.2s linear;
  }
  &-leave-active {
    transition: all 0.1s linear;
  }
}
</style>
