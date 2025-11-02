<template>
  <div>
    <PageLoadingBar v-if="$route.params.venueId && !dataLoaded" />
    <div v-if="!$route.params.venueId || dataLoaded" class="page-details">
      <h1>{{ $t('space.features.label_header') }}</h1>
      <form class="venue-form" @submit.prevent>
        <div class="checkbox-group form-input">
          <InputHeader :title="$t('space.features.page_description')" />
          <FormCheckbox
            v-for="(val, key) in spaceStaticFeatures"
            :id="`check-${val.feature_name}`.toLowerCase()"
            :key="key"
            v-model="form.features[val.feature_id]"
            :inline="true"
            :icon-classes="[
              `fa-solid fa-${$t(
                `filter.feature.${val.feature_name}.icon`
              )} fa-xs`
            ]"
            :label="$t(`filter.feature.${val.feature_name}.title`)"
          />
        </div>
        <WMButton
          v-if="!$route.params.spaceId"
          :disabled="isSaving"
          straight
          icon-class-name="fa-solid fa-arrow-right fa-lg"
          @click="mainAction"
        >
          <span style="margin-left: 5px">{{
            $t('space.details.button_label_primary')
          }}</span>
        </WMButton>
      </form>
    </div>
  </div>
</template>

<script lang="ts">
import {
  defineComponent,
  watch,
  ref,
  computed,
  onMounted,
  SetupContext
} from '@vue/composition-api';
import { cloneDeep } from 'lodash';
import FormCheckbox from '@/shared/components/form/FormCheckbox.vue';
import { ROUTE_LIST_NAMES } from '@/config/router/appRoutes';
import PageLoadingBar from '@/shared/components/PageLoadingBar.vue';
import toJSON from '@/api/base/toJSON';
import getFeatures from '@/api/space/getFeatures';
import { lnManager } from '@/i18n/lnManager';
import useAsyncPage, {
  UseAsyncPageReturn
} from '@/shared/composables/useAsyncPage';
import InputHeader from '@/components/InputHeader.vue';
import { Nullable } from '@/typings/global';
import { useToast } from 'vue-toastification/composition';

export default defineComponent({
  components: {
    InputHeader,
    FormCheckbox,
    PageLoadingBar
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
    const form = ref<any>({});
    const formLoaded = ref<any>({});
    const isSaving = ref<boolean>(false);
    const venueId = ref<Nullable<number>>(null);
    const toast = useToast();

    const spaceDetails = computed(
      () => globalThis.$store.getters['$_vendor/spaceDetails']
    );
    const spaceStaticFeatures = computed(
      () => globalThis.$store.getters['$_vendor/spaceStaticFeatures']
    );

    watch(
      () => spaceDetails.value,
      () => {
        if (spaceDetails.value) {
          form.value = spaceDetails.value;
        }
      },
      { immediate: true }
    );

    watch(
      () => props.revert,
      () => {
        if (props.revert) {
          form.value.features = cloneDeep(formLoaded.value);
        }
      },
      { immediate: true }
    );

    const dataFetch = async () => {
      formLoaded.value = {};
      const { spaceId, venueId: _venueId } = root.$route.params;
      form.value.venueId = _venueId || venueId.value;

      if (spaceId) {
        const features = await toJSON(getFeatures(spaceId));
        form.value.features = [...features, ...spaceStaticFeatures.value]
          .map(f => f.feature_id)
          .reduce((obj, key) => {
            if (!Object.prototype.hasOwnProperty.call(obj, key)) {
              return {
                ...obj,
                [key]: false
              };
            } else {
              obj[key] = true;
              return {
                ...obj
              };
            }
          }, {});
        formLoaded.value = cloneDeep(form.value.features);
      }
    };

    watch(
      () => props.onSave,
      () => {
        if (props.onSave) {
          dataFetch();
        }
      },
      { immediate: true }
    );

    const checkErrors = () => {
      return [];
    };

    const { dataLoaded, callAPIAction }: UseAsyncPageReturn = useAsyncPage();

    const mainAction = async () => {
      emit('clicked');
      globalThis.$store.commit('$_vendor/SET_SPACE_DETAILS', form.value);
      isSaving.value = true;

      if (root.$route.params.spaceId) {
        // TODO: implement update space logic
      } else {
        try {
          const spaceResponse = await globalThis.$store.dispatch(
            '$_vendor/createSpace'
          );
          if (spaceResponse) {
            globalThis.$router.push({
              path:
                lnManager.storageLanguage !== 'undefined' &&
                globalThis.$i18n.locale !== 'nl'
                  ? `/${globalThis.$i18n.locale}/${ROUTE_LIST_NAMES.SUCCESS.SPACE_CREATED}`
                  : `/${ROUTE_LIST_NAMES.SUCCESS.SPACE_CREATED}`
            });
          }
        } catch (err) {
          const toastText = root.$i18n.t(
            `common.errors.${
              err.status === 500
                ? 'something_wrong'
                : 'onboarding.mandatory_fields'
            }`
          );
          toast.error(toastText);
          console.log(err);
        }
      }
      isSaving.value = false;
    };

    watch(
      () => form.value.features,
      () => {
        if (formLoaded.value && form.value.features) {
          emit('settingsChanged', {
            page: 'features',
            data: form.value.features,
            prevData: formLoaded.value
          });
        }
      },
      { deep: true, immediate: true }
    );

    onMounted(async () => {
      const venueIdFromStorage: Nullable<string> =
        globalThis.$store.getters['$_vendor/venueId'] ||
        localStorage.getItem('createdVenueId');
      venueId.value = venueIdFromStorage ? parseInt(venueIdFromStorage) : null;

      form.value = { features: {} };
      await callAPIAction('$_vendor/loadSpaceFromStorage');
      await callAPIAction('$_vendor/loadSpaceStaticFeatures');
      await dataFetch();
    });

    return {
      dataLoaded,
      form,
      isSaving,
      spaceStaticFeatures,
      checkErrors,
      mainAction
    };
  }
});
</script>
