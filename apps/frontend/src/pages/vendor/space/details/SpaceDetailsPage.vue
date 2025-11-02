<template>
  <div>
    <PageLoadingBar v-if="$route.params.venueId && !dataLoaded" />
    <div v-if="!$route.params.venueId || dataLoaded" class="page-details">
      <h1>{{ $t('space.details.label_header') }}</h1>
      <form class="venue-form" @submit.prevent>
        <WMInput
          id="name"
          :value="form.name"
          data-gtm="space_details_form_space_name_input"
          :inline="true"
          :required="true"
          :label="$t('space.details.input_label_space_name')"
          :placeholder="
            $t('space.details.input_placeholder_space_name')
          "
          :error="form.errors('name')"
          :desc="
            $t('space.details.input_description_space_name', {
              space_name: form.name
            })
          "
          @input="form.name = $event.trim()"
        />
        <WMTextArea
          id="description"
          :value="form.description"
          data-gtm="space_details_form_space_description_input"
          :label="$t('space.details.input_label_space_about')"
          is-label-html
          :placeholder="
            $t('space.details.input_placeholder_space_about')
          "
          :max-length="1000"
          :required="true"
          :rows="8"
          :inline="true"
          :error="form.errors('description')"
          :is-space-details-page="true"
          @input="form.description = $event.trim()"
        />
        <WMInput
          v-model="form.accessInstructions"
          data-gtm="space_details_form_space_instructions_input"
          :inline="true"
          :label="$t('space.details.input_label_space_address')"
          :placeholder="
            $t('space.details.input_placeholder_space_address')
          "
          :error="form.errors('address')"
        />
        <ActivitiesSelector
          id="activities"
          v-model="form.activities"
          data-gtm="space_details_form_space_activities_selector"
          :inline="true"
          :label="$t('space.details.input_label_space_activities')"
          :required="true"
          :error="form.errors('activities')"
          :space-id="String($route.params.spaceId)"
        />
        <div id="images" class="photo-selector">
          <div class="label">
            <span class="required">*</span>
            {{ $t('space.details.label_photo_selector') }}
          </div>
          <div class="info">
            {{ $t('space.details.label_photo_selector_info') }}
          </div>
          <MultiplePhotoSelector
            v-model="form.images"
            :entity-type="'SPACE'"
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
        <div v-if="form._generalError" class="error-message">
          {{ form._generalError }}
        </div>
        <WMButton
          v-if="isSettingsChanged && !form.id"
          data-gtm="space_details_form_continue_button"
          :disabled="!canContinue"
          :class="{ 'can-continue': canContinue }"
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
import {cloneDeep, isEqual} from 'lodash';
import MultiplePhotoSelector from '@/shared/components/multiple-photo-selector/MultiplePhotoSelector.vue';
import SpaceDetailsForm from '@/pages/vendor/space/details/forms/SpaceDetailsForm';
import { ROUTE_LIST_NAMES } from '@/config/router/appRoutes';
import PageLoadingBar from '@/shared/components/PageLoadingBar.vue';
import ActivitiesSelector from '@/pages/vendor/space/details/ActivitiesSelector.vue';
import toJSON from '@/api/base/toJSON';
import { loadSpaceImages } from '@/shared/api-modules/vendor.api';
import getSpace from '@/api/space/getById';
import {
  defineComponent,
  ref,
  computed,
  watch,
  getCurrentInstance,
  onMounted,
  SetupContext
} from '@vue/composition-api';
import useAsyncPage, {
  UseAsyncPageReturn
} from '@/shared/composables/useAsyncPage';

export default defineComponent({
  components: {
    MultiplePhotoSelector,
    PageLoadingBar,
    ActivitiesSelector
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
    const instance = getCurrentInstance();

    const errors = ref<any>([]);
    const form = ref(new SpaceDetailsForm());
    const formLoaded = ref<any>({});
    const isImagesShouldReset = ref<boolean>(false);
    const space = ref<any>(null);
    const spaceDetails = computed(
      () => globalThis.$store.getters['$_vendor/spaceDetails']
    );
    const venueId = computed(
      () => globalThis.$store.getters['$_vendor/venueId']
    );

    const canContinue = computed(() => {
      const keys = form.value.requiredFields();
      const filled = Object.keys(form.value).filter(
        key =>
          keys.includes(key) &&
          (Array.isArray(form.value[key])
            ? !form.value[key].length
            : !form.value[key])
      );
      return filled.length === 0;
    });

    const isSettingsChanged = computed(() => {
      if (formLoaded.value !== {}) {
        return JSON.stringify(form.value) !== JSON.stringify(formLoaded.value);
      }
      return false;
    });

    watch(
      () => spaceDetails.value,
      value => {
        if (value) {
          form.value.loadFromModel(spaceDetails.value);
          form.value.venueId = root.$route.params.venueId || venueId.value;
        }
      },
      { immediate: true }
    );

    watch(
      () => props.revert,
      () => {
        if (props.revert) {
          form.value = cloneDeep(formLoaded.value);
          isImagesShouldReset.value = true;
        }
      },
      { immediate: true }
    );

    watch(
      () => props.onSave,
      () => {
        if (props.onSave) {
          formLoaded.value = cloneDeep(form.value);
        }
      },
      { immediate: true }
    );

    watch(
      () => form.value,
      () => {
        if (formLoaded.value === {} || !form.value.id) return;
        emit('settingsChanged', {
          page: 'details',
          data: form.value,
          prevData: formLoaded.value,
          extra: form.value.images
        });
      },
      { deep: true, immediate: true }
    );

    const onImagesLoaded = (): void => {
      isImagesShouldReset.value = false;
    };

    const checkErrors = () => {
      errors.value = [];
      form.value.validate(instance);
      Object.keys(form.value).forEach(key => {
        const err = form.value.errors(key);
        if (err) {
          errors.value.push(key);
        }
      });
      if (errors.value.length) {
        root.$scrollTo(`#${errors.value[0]}`, 1500, { offset: -100 });
      }
      return errors.value;
    };

    const { dataLoaded, callAPIAction }: UseAsyncPageReturn = useAsyncPage();

    const mainAction = async () => {
      checkErrors();
      if (!errors.value.length) {
        globalThis.$store.commit('$_vendor/SET_SPACE_DETAILS', form.value);
        globalThis.$router.push({
          name: ROUTE_LIST_NAMES.ONBOARDING.SPACE.CONFIGURATIONS,
          params: { venueId: root.$route.params.venueId }
        });
      }
    };

    watch(
      () => form.value,
      () => {
        if (
          !form.value.name ||
          !form.value.description ||
          !form.value.activities.length ||
          form.value.images.length < 3
        )
          return;
        globalThis.$store.commit('$_vendor/SET_SPACE_DETAILS', form.value);
      },
      { deep: true, immediate: true }
    );

    onMounted(async () => {
      const { spaceId, venueId: _venueId } = root.$route.params;
      await callAPIAction('$_vendor/initStaticSpaceData');
      await callAPIAction('$_vendor/loadSpaceFromStorage');
      form.value.venueId = _venueId || venueId.value;
      globalThis.$store.commit('$_vendor/SET_VENUE_ID', form.value.venueId);

      if (spaceId) {
        space.value = await toJSON(getSpace(spaceId));
        space.value = {
          ...space.value,
          space_images: await loadSpaceImages(space.value.space_id)
        };
        form.value.loadFromAPI(space.value);
        form.value.activities = form.value.activities.map(activity => {
          return {
            value: true,
            id: activity.category_id,
            category_name: activity.category_name
          };
        });
        formLoaded.value = cloneDeep(form.value);
      }
    });

    return {
      canContinue,
      dataLoaded,
      form,
      isImagesShouldReset,
      isSettingsChanged,
      checkErrors,
      mainAction,
      onImagesLoaded
    };
  }
});
</script>
