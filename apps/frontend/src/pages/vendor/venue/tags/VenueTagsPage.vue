<template>
  <div class="venue-tags">
    <h1 class="venue-tags-title">{{ $t('tag.onboarding.title') }}</h1>
    <p class="venue-tags-description">
      {{ $t('tag.onboarding.description') }}
    </p>
    <h2 class="venue-tags-list-title">
      {{ $t('tag.onboarding.list_title') }}
    </h2>
    <div class="tags-list-items">
      <WMButton
        v-for="(tag, index) in allTagsLocalized"
        :key="index"
        :class="[
          'tag-item',
          { 'item-selected': venueTags.includes(tag.tag_id) }
        ]"
        color="accent"
        data-gtm="venue_tag_button"
        :small="true"
        @click="onTagClick(tag)"
      >
        {{ tag[locale] }}
      </WMButton>
    </div>
    <transition name="appear">
      <div v-if="errorMessageStatus" class="error-message">
        {{ $t('tag.onboarding.error_message') }}
      </div>
    </transition>
    <WMButton
      v-if="!$route.params.venueId && !isSaving"
      data-gtm="venue_tags_continue_button"
      :disabled="isSaving"
      icon-class-name="fa-solid fa-arrow-right fa-lg"
      straight
      @click="mainAction"
    >
      <span style="margin-left: 5px">{{
        $t('onboarding.venue.catering.button_label_primary')
      }}</span>
    </WMButton>
    <div class="loader-container">
      <div v-if="!$route.params.venueId && isSaving" class="loader"></div>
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
  SetupContext,
  reactive
} from '@vue/composition-api';
import { isEqual } from 'lodash';
import { ROUTE_LIST_NAMES } from '@/config/router/appRoutes';
import { GeoPagesRoutes } from '@/GeoPages/geopages.const';
import SaveFooter from '@/pages/profile/components/SaveFooter.vue';
import EventBus from '@/shared/services/eventBus';
import { UseQueryReturn } from '@vue/apollo-composable/dist/useQuery';
import {
  AddNewVenueTagsMutation,
  AddNewVenueTagsMutationVariables,
  GetAllTagsQuery,
  GetAllTagsQueryVariables,
  GetVenueTagsQuery,
  GetVenueTagsQueryVariables,
  useAddNewVenueTagsMutation,
  useGetAllTagsQuery,
  useGetVenueTagsQuery,
  VenueTag
} from '@/generated-types/graphql.types';
import { useGetLocalizedPath } from '@/util/globalHelpers';
import { UseMutationReturn } from '@vue/apollo-composable/dist/useMutation';
import VenueDetailsForm from '@/pages/vendor/venue/details/forms/VenueDetailsForm';
import { ApolloQueryResult } from 'apollo-client/core/types';
import { useToast } from 'vue-toastification/composition';

const scrollOffset = {
  name: -140,
  images: -100,
  workingTime: -120,
  description: -200,
  placeID: -110,
  contactName: -110,
  contactPhone: -110
};

export default defineComponent({
  components: {
    SaveFooter
  },
  props: {
    venue: {
      type: Object,
      default: () => {}
    }
  },
  setup(props: any, context: SetupContext) {
    const { root, emit } = context;
    const toast = useToast();

    const isSaving = ref<boolean>(false);
    const isInformingVenueUpdated = ref<boolean>(false);
    const loadedForm = ref<any>({});
    const locale = computed<string>(() =>
      globalThis.$i18n.locale.toLowerCase()
    );
    const selectedTagsIds = ref<number[]>([]);
    const selectedTagsIdsBackup = ref<number[]>([]);
    const errorMessageStatus = ref<boolean>(false);

    const venueTags = computed(
      () => globalThis.$store.getters['$_vendor/venueTags']
    );
    const allTagsLocalized = ref<number[]>([]);
    const venueDetails = computed(
      () => globalThis.$store.getters['$_vendor/venueDetails']
    );

    const getVenueTagsQueryVariables = reactive<GetVenueTagsQueryVariables>({
      slug: props.venue ? props.venue.slug : ''
    });
    const getVenueTagsQueryOptions = reactive({
      enabled: !!root.$route.params.venueId
    });
    const {
      refetch: refetchVenueTags,
      onResult: onVenueTagsResult
    }: UseQueryReturn<GetVenueTagsQuery, GetVenueTagsQueryVariables> =
      useGetVenueTagsQuery(
        getVenueTagsQueryVariables,
        getVenueTagsQueryOptions
      );

    onVenueTagsResult((result: ApolloQueryResult<GetVenueTagsQuery>) => {
      selectedTagsIds.value =
        result.data?.specific_instance_by_slug?.venue_tags.map(
          tag => tag.tag_id
        ) || ([] as VenueTag[]);
      selectedTagsIdsBackup.value = [...selectedTagsIds.value];
      setVenueTags();
    });

    watch(
      () => venueTags.value,
      () => {
        selectedTagsIds.value = venueTags.value;
      },
      { immediate: true }
    );

    const allTagsQueryOptions = reactive({
      enabled: true
    });
    const {
      onResult
    }: UseQueryReturn<GetAllTagsQuery, GetAllTagsQueryVariables> =
      useGetAllTagsQuery(allTagsQueryOptions);

    onResult((result: ApolloQueryResult<GetAllTagsQuery>) => {
      if (result?.loading) return;

      allTagsLocalized.value = result.data?.get_all_tags
        .map(tag => {
          return {
            ...tag,
            value: tag.tag_id,
            label: `${tag[locale.value]} (${tag.importance})`
          };
        })
        .sort((a, b) =>
          a[locale.value].localeCompare(
            b[locale.value],
            globalThis.$i18n.locale
          )
        ); // sorted alphabetically
    });

    const {
      mutate: addNewVenueTagsMutation
    }: UseMutationReturn<
      AddNewVenueTagsMutation,
      AddNewVenueTagsMutationVariables
    > = useAddNewVenueTagsMutation();

    const onTagClick = (tag: VenueTag): void => {
      if (selectedTagsIds.value.includes(tag.tag_id)) {
        selectedTagsIds.value.splice(
          selectedTagsIds.value.indexOf(tag.tag_id),
          1
        );
      } else {
        selectedTagsIds.value.push(tag.tag_id);
      }
      (root as any).$route.params.venueId
        ? setVenueTags()
        : saveDataToLocalStorage();
      emit('settingsChanged', true);
    };

    const isSettingsChanged = computed(() => {
      const tags = [...selectedTagsIds.value].sort((a, b) => a - b);
      const tagsBackup = [...selectedTagsIdsBackup.value].sort((a, b) => a - b);
      return !isEqual(tags, tagsBackup);
    });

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
      selectedTagsIds.value = [...selectedTagsIdsBackup.value];
      setVenueTags();
    };

    const saveDataToLocalStorage = () => {
      if (!(root as any).$route.params.venueId) {
        globalThis.$store.commit(
          '$_vendor/SET_SELECTED_TAGS',
          selectedTagsIds.value
        );
      }
    };

    const setVenueTags = () => {
      globalThis.$store.commit(
        '$_vendor/SET_VENUE_TAGS',
        selectedTagsIds.value
      );
    };

    watch(
      () => selectedTagsIds.value,
      tags => {
        if (errorMessageStatus.value && tags.length > 2) {
          errorMessageStatus.value = false;
        }
      },
      { immediate: true, deep: true }
    );

    const form = ref<any>(new VenueDetailsForm());
    const errors = ref<string[]>([]);

    const checkFormValid = (): boolean => {
      errors.value = [];
      form.value.validate();
      Object.keys(form.value).forEach(key => {
        const err = form.value.errors(key);
        if (err) {
          errors.value.push(key);
        }
      });

      return errors.value.length === 0;
    };

    const checkErrors = (): string[] => {
      if (selectedTagsIds.value.length < 3) {
        errorMessageStatus.value = true;
        return false;
      }
      if (!root.$route.params.venueId) {
        form.value.loadFromModel(venueDetails.value);
        if (!checkFormValid()) {
          const errorsFormatted = errors?.value.map(error => {
            return {
              name: error,
              offset: scrollOffset[error] || 0
            };
          });
          globalThis.$router.push({
            name: ROUTE_LIST_NAMES.ONBOARDING.VENUE.MAIN,
            params: { errors: errorsFormatted }
          });
          return false;
        }
        return true;
      }
      return true;
    };

    const createVenueTags = (id: number): number => {
      return addNewVenueTagsMutation({
        tagIds: selectedTagsIds.value,
        venueId: id
      });
    };

    const onSaveChanges = (): void => {
      if (!checkErrors()) return;
      createVenueTags(props.venue.id)
        .then(() => {
          refetchVenueTags();
          startInformingVenueUpdated();
        })
        .catch(cancelInformingVenueUpdated);
    };

    const mainAction = async () => {
      if (!checkErrors()) return;

      isSaving.value = true;
      try {
        const venueResponse = await globalThis.$store.dispatch(
          '$_vendor/createVenue'
        );
        localStorage.setItem('createdVenueId', venueResponse.venue_id);
        createVenueTags(venueResponse.venue_id).then(() => {
          EventBus.$emit('finishVenueCreation');
          const name =
            globalThis.$i18n.locale && globalThis.$i18n.locale !== 'nl'
              ? `${globalThis.$i18n.locale}-${ROUTE_LIST_NAMES.SUCCESS.VENUE_CREATED}`
              : ROUTE_LIST_NAMES.SUCCESS.VENUE_CREATED;
          globalThis.$router.push({
            name,
            params: {
              venueId: venueResponse.venue_id,
              venueName: venueResponse.venue_name
            }
          });
        });
      } catch (e: any) {
        const toastText = root.$i18n.t(
          `common.errors.${
            e.status === 500
              ? 'something_wrong'
              : 'onboarding.mandatory_fields'
          }`
        );
        toast.error(toastText);
      }
      isSaving.value = false;
    };

    return {
      allTagsLocalized,
      errorMessageStatus,
      GeoPagesRoutes,
      isInformingVenueUpdated,
      isSaving,
      loadedForm,
      locale,
      selectedTagsIds,
      venueTags,
      useGetLocalizedPath,
      cancelInformingVenueUpdated,
      checkErrors,
      hasChanges,
      isChangesSaved,
      mainAction,
      onTagClick,
      onRevert,
      onSaveChanges,
      startInformingVenueUpdated
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';
@use 'src/shared/scss/base/pages';

.loader-container {
  width: 100%;
  display: flex;
  justify-content: center;
  align-items: center;
}
.loader {
  border: 10px solid var.$gray-border;
  border-top: 10px solid var.$blue-1;
  border-radius: 50%;
  width: 32px;
  height: 32px;
  animation: spin 2s linear infinite;
}
@keyframes spin {
  0% {
    transform: rotate(0deg);
  }
  100% {
    transform: rotate(360deg);
  }
}

.venue-tags {
  &-title {
    margin-bottom: 20px;
    @include mixins.font-28px-38lh-Black;
  }
  &-description {
    margin-bottom: 32px;
    @include mixins.font-18px-24lh-Regular;
  }
  &-list-title {
    margin-bottom: 24px;
    @include mixins.font-16px-22lh-Medium;
  }

  .tags-list-items {
    display: flex;
    flex-wrap: wrap;
    margin-bottom: 40px;
  }
  .tag-item {
    margin-right: 10px;
    margin-bottom: 10px;
  }
  .error-message {
    color: red;
    margin-bottom: 20px;
  }
  .appear {
    &-enter,
    &-leave-to {
      max-height: 0;
      opacity: 0;
    }
    &-enter-to,
    &-leave {
      max-height: 17px;
      opacity: 1;
    }
    &-enter-active,
    &-leave-active {
      transition: all 0.15s ease-in-out;
    }
  }
  .item-selected {
    background-color: var.$blue-1;
    color: #fff;
  }
}
</style>
