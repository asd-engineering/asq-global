<template>
  <div class="tags-list">
    <div class="section-title">
      <span>{{ $t('tag.title') }}</span>
      <i
        v-if="isAdmin"
        class="fa-solid fa-circle-plus fa-lg add-tag-icon"
        @click="openNewVenueTagModal"
      />
    </div>
    <div class="tags-list-items">
      <div v-for="(tag, index) in tags" :key="index" class="tag-item">
        <div class="tag-item__content">
          <router-link
            :to="
              useGetLocalizedPath(
                `${GeoPagesRoutes.CITIES}${
                  city.seo_entity_slug
                }/${encodeURIComponent(tag[locale])}`
              )
            "
            target="_blank"
            rel="nofollow"
          >
            <WMButton
              v-if="reference === 'venue'"
              data-gtm="venue_tag_button"
              :color="'accent'"
              :small="true"
              @click="onTagClick(tag)"
            >
              {{
                $t('tag.venue_page_button', {
                  tag: tag[locale],
                  city: city.seo_entity_name
                })
              }}
            </WMButton>
          </router-link>
          <i
            v-if="isAdmin"
            class="fa-solid fa-trash fa-lg"
            @click="deleteVenueTag(tag)"
          />
          <router-link
            :to="
              useGetLocalizedPath(
                `${GeoPagesRoutes.CITIES}${
                  city.seo_entity_slug
                }/${encodeURIComponent(tag[locale])}`
              )
            "
            target="_blank"
            rel="nofollow"
          >
            <WMButton
              v-if="reference === 'space'"
              data-gtm="space_tag_button"
              :color="'accent'"
              :small="true"
              @click="onTagClick(tag)"
            >
              {{ tag[locale] }}
            </WMButton>
          </router-link>
        </div>
      </div>
    </div>
    <WMModal v-model="newVenueTagModalOpened" class="new-venue-tag-modal">
      <form class="new-venue-tag-form" @submit.prevent="addNewTag($v)">
        <h1>{{ $t('tag.modal.title') }}</h1>
        <div class="new-venue-tag-form__inputs">
          <p>{{ $t('tag.modal.choose_tag') }}</p>
          <div class="new-venue-tag-form-tags">
            <WMCheckbox
              v-for="(tag, _key) in allTagsLocalized"
              :key="_key"
              :value="selectedTagsIds.includes(tag.tag_id)"
              :label="tag[locale]"
              @click="handleTagClick(tag.tag_id)"
            >
            </WMCheckbox>
          </div>
          <p>{{ $t('tag.modal.create_new_text') }}</p>
          <WMInput
            v-model="$v.newTagForm.tagNameNl.$model"
            class="new-venue-tag-form__tag-name-nl"
            placeholder="inspirerende locatie"
            :label="$t('tag.modal.tag_dutch_name_label')"
            required
            :error="formErrors.tagNameNl"
            :disabled="!!newTagForm.selectedTagId"
            :max-length="30"
          />
          <WMInput
            v-model="$v.newTagForm.tagNameEn.$model"
            class="new-venue-tag-form__tag-name-en"
            placeholder="inspiring location"
            :label="$t('tag.modal.tag_english_name_label')"
            required
            :error="formErrors.tagNameEn"
            :disabled="!!newTagForm.selectedTagId"
            :max-length="30"
          />
          <WMInput
            v-model="$v.newTagForm.tagImportance.$model"
            class="new-venue-tag-form__tag-importance"
            :label="$t('tag.modal.tag_importance_label')"
            :input-type="'number'"
            :max-length="2"
            required
            :disabled="!!newTagForm.selectedTagId"
          />
          <WMButton
            class="new-venue-tag-form__submit-button"
            straight
            :disabled="$v.newTagForm.$invalid"
            :icon-class-name="
              $v.newTagForm.$invalid ? '' : 'fa-solid fa-circle-plus'
            "
            small
          >
            <span :style="$v.newTagForm.$invalid ? '' : 'margin-left: 5px'">{{
              $t('tag.modal.button_text')
            }}</span>
          </WMButton>
        </div>
      </form>
    </WMModal>
  </div>
</template>

<script lang="ts">
import {
  defineComponent,
  computed,
  ref,
  reactive,
  watch,
  SetupContext
} from '@vue/composition-api';
import {
  VenueTag,
  CreateNewTagMutation,
  AddNewVenueTagsMutation,
  AddNewVenueTagsMutationVariables,
  useAddNewVenueTagsMutation,
  useCreateNewTagMutation,
  GetAllTagsQuery,
  GetAllTagsQueryVariables,
  useGetAllTagsQuery,
  SeoEntity,
  GetVenueTagsQuery,
  GetVenueTagsQueryVariables,
  useGetVenueTagsQuery,
  GetSpaceTagsQuery,
  GetSpaceTagsQueryVariables,
  useGetSpaceTagsQuery,
  CreateNewTagMutationVariables
} from '@/generated-types/graphql.types';
import { useGetLocalizedPath } from '@/util/globalHelpers';
import { validationMixin, Validation } from 'vuelidate';
import {
  minValue,
  maxValue,
  numeric,
  maxLength,
  requiredIf
} from 'vuelidate/lib/validators';
import { ServerErrors } from '@/util/graphql';
import { GeoPagesRoutes } from '@/GeoPages/geopages.const';
import {
  UseQueryReturn,
  UseQueryOptions
} from '@vue/apollo-composable/dist/useQuery';
import { UseMutationReturn } from '@vue/apollo-composable/dist/useMutation';
import { ApolloQueryResult } from 'apollo-client/core/types';

export default defineComponent({
  mixins: [validationMixin],
  validations: {
    newTagForm: {
      tagNameNl: {
        maxLength: maxLength(50),
        requiredIf: requiredIf(function (this: any) {
          return this.newTagForm.tagNameEn.trim();
        })
      },
      tagNameEn: {
        maxLength: maxLength(50),
        requiredIf: requiredIf(function (this: any) {
          return this.newTagForm.tagNameNl.trim();
        })
      },
      tagImportance: {
        numeric,
        maxValue: maxValue(10),
        minValue: minValue(1),
        requiredIf: requiredIf(function (this: any) {
          return this.newTagForm.tagNameEn.trim();
        })
      }
    }
  },
  props: {
    city: {
      type: Object as () => SeoEntity,
      required: true
    },
    reference: {
      type: String,
      required: true
    },
    slug: {
      type: String,
      default: ''
    }
  },
  setup(props: any, context: SetupContext) {
    const { root } = context;
    const venueId = ref<number>(0);
    const tags = ref<VenueTag[]>([]);
    const selectedTagsIds = ref<number[]>([]);
    const locale = computed<string>(() =>
      globalThis.$i18n.locale.toLowerCase()
    );
    const newVenueTagModalOpened = ref<boolean>(false);
    const newTagForm = ref<{
      tagNameNl: string;
      tagNameEn: string;
      tagImportance: number;
    }>({
      tagNameNl: '',
      tagNameEn: '',
      tagImportance: 1
    });
    const formErrors = ref<{ tagNameNl: string; tagNameEn: string }>({
      tagNameNl: '',
      tagNameEn: ''
    });
    const user = computed<any>(() => globalThis.$store.getters['$_app/user']);
    const isAdmin = computed<boolean>(() => {
      if (props.reference === 'space') {
        return false;
      }
      return user.value?.is_admin;
    });

    const {
      refetch: refetchVenueTags,
      onResult: onVenueTagsResult
    }: UseQueryReturn<GetVenueTagsQuery, GetVenueTagsQueryVariables> =
      useGetVenueTagsQuery(
        {
          slug: props.slug
        },
        {
          enabled: props.reference === 'venue'
        }
      );

    onVenueTagsResult((result: ApolloQueryResult<GetVenueTagsQuery>) => {
      if (!result?.data?.specific_instance_by_slug) return;

      venueId.value = result.data?.specific_instance_by_slug?.venue_id || 0;
      tags.value =
        result.data?.specific_instance_by_slug?.venue_tags ||
        ([] as VenueTag[]);
      selectedTagsIds.value = tags.value.map(tag => tag.tag_id);
    });

    const {
      onResult: onSpaceTagsResult
    }: UseQueryReturn<GetSpaceTagsQuery, GetSpaceTagsQueryVariables> =
      useGetSpaceTagsQuery(
        {
          slug: props.slug
        },
        {
          enabled: props.reference === 'space'
        }
      );

    onSpaceTagsResult((result: ApolloQueryResult<GetSpaceTagsQuery>) => {
      tags.value =
        result.data?.specific_instance_by_slug?.venue?.venue_tags ||
        ([] as VenueTag[]);
    });

    const {
      mutate: createNewTagMutation
    }: UseMutationReturn<CreateNewTagMutation, CreateNewTagMutationVariables> =
      useCreateNewTagMutation();

    const {
      mutate: addNewVenueTagsMutation
    }: UseMutationReturn<
      AddNewVenueTagsMutation,
      AddNewVenueTagsMutationVariables
    > = useAddNewVenueTagsMutation();
    const allTagsQueryOptions = reactive<
      UseQueryOptions<GetAllTagsQuery, GetAllTagsQueryVariables>
    >({
      enabled: newVenueTagModalOpened.value
    });
    const {
      refetch: refetchAllTags,
      onResult
    }: UseQueryReturn<GetAllTagsQuery, GetAllTagsQueryVariables> =
      useGetAllTagsQuery(allTagsQueryOptions);
    const allTagsLocalized = ref<any>([]);

    /**
     * @description
     * This watcher is responsible for cleaning the newTagForm details when the modal is closed.
     */
    watch(
      () => newVenueTagModalOpened.value,
      (newValue, oldValue) => {
        if (newValue !== oldValue && !newValue) {
          newTagForm.value = {
            tagNameNl: '',
            tagNameEn: '',
            tagImportance: 1
          };
          formErrors.value.tagNameEn = '';
          formErrors.value.tagNameNl = '';
        }
      },
      { immediate: true }
    );

    const handleTagClick = (tagID: number): void => {
      if (selectedTagsIds.value.includes(tagID)) {
        selectedTagsIds.value.splice(selectedTagsIds.value.indexOf(tagID), 1);
      } else {
        selectedTagsIds.value.push(tagID);
      }
    };
    /**
     * @description
     * This function sends GTM event when the tag button is clicked.
     * @param tag
     */
    const onTagClick = (tag: VenueTag): void => {
      globalThis.$gtm.trackEvent({
        event: 'tag_clicked',
        category: 'tags',
        action: 'click',
        label: 'Tag clicked',
        value: tag.nl,
        noninteraction: false
      });
    };

    const updateVenueTags = () => {
      addNewVenueTagsMutation({
        tagIds: selectedTagsIds.value,
        venueId: venueId.value
      })
        .then(() => {
          refetchVenueTags();
        })
        .catch(error => {
          console.error(error);
        });
    };

    /**
     * @description
     * This function triggers the GraphQL mutation to remove the selected tag from the venue.
     * Available only for admin users.
     * @param tag
     */
    const deleteVenueTag = (tag: VenueTag): void => {
      selectedTagsIds.value.splice(
        selectedTagsIds.value.indexOf(tag.tag_id),
        1
      );
      updateVenueTags();
    };

    /**
     * @description
     * On the click of the add tag icon, the available tags are requested from the server (see onResult).
     */
    const openNewVenueTagModal = (): void => {
      newVenueTagModalOpened.value = true;
      allTagsQueryOptions.enabled = true;
      refetchAllTags();
    };

    /**
     * @description
     * Watcher of the useGetAllTagsQuery.
     * If the results are still loading, do nothing.
     * When the results are loaded from the server, the tags are sorted alphabetically and the modal is opened.
     * Waiting for the server results is necessary to properly set the slots of the Select.vue in the modal.
     */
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

    /**
     * @description
     * This function triggers the GraphQL mutation to add a new tag to the venue.
     * Available only for admin users.
     * @param form
     */
    const addNewTag = (form: Validation): void => {
      if (form.$invalid) {
        return;
      }

      const { tagNameNl, tagNameEn, tagImportance } = newTagForm.value;

      if (tagNameNl.length) {
        createNewTagMutation({
          tagNameNl: tagNameNl,
          tagNameEn: tagNameEn,
          tagImportance: tagImportance
        })
          .then(res => {
            selectedTagsIds.value.push(res.data.add_new_tag[0].tag_id);
            updateVenueTags();
            newVenueTagModalOpened.value = false;
            form.$reset();
          })
          .catch(({ graphQLErrors }) => {
            const graphQLError = ServerErrors.extractGQLError(graphQLErrors);
            if (graphQLError && graphQLError.error?.key) {
              const _error = root.$i18n
                .t(`tag.errors.${graphQLError.error.key}`) as string;
              formErrors.value.tagNameEn = _error;
              formErrors.value.tagNameNl = _error;
            }
          });
      } else {
        updateVenueTags();
        newVenueTagModalOpened.value = false;
      }
    };

    return {
      allTagsLocalized,
      formErrors,
      isAdmin,
      locale,
      newTagForm,
      newVenueTagModalOpened,
      selectedTagsIds,
      tags,
      GeoPagesRoutes,
      addNewTag,
      deleteVenueTag,
      encodeURIComponent,
      handleTagClick,
      onTagClick,
      openNewVenueTagModal,
      useGetLocalizedPath
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.tags-list {
  @include mixins.flex-column-stretch-start;
  margin: 0 0 40px;
  .modal__wrapper::v-deep {
    .modal__popup {
      width: 80%;
      max-width: 1000px;
    }
  }
  .new-venue-tag-form {
    width: 100%;
    text-align: center;
    word-break: break-word;

    &__inputs {
      display: flex;
      flex-direction: column;
      .form-input {
        margin-bottom: 20px;
      }
      p {
        margin-bottom: 4px;
        @include mixins.font-14px-20lh-Medium;
      }
    }
    &-tags {
      margin-bottom: 20px;
      display: flex;
      justify-content: space-between;
      flex-wrap: wrap;
      max-height: 192px;
      overflow-y: scroll;
      .checkbox::v-deep {
        margin-right: 24px;
        .checkbox__icon {
          height: 16px;
          width: 16px;
        }
      }
    }
    &__submit-button {
      width: 160px;
      margin: 0 auto;
    }
    h1 {
      color: var.$dark-1;
      margin: 0 0 20px;
    }
  }

  .section-title {
    @include mixins.flex-center;
    margin: 0 0 20px;
    border: none;
    width: 100%;

    @include mixins.font-20px-26lh-Regular;
    color: var.$dark-1;

    @media #{var.$small} {
      margin: 0 0 10px;
      @include mixins.font-18px-24lh-Regular;
    }

    @media #{var.$small-s} {
      justify-content: center;
    }

    .add-tag-icon {
      color: var.$blue-1;
      cursor: pointer;
      margin-left: 10px;
    }
  }

  .tags-list-items {
    @include mixins.flex-center;
    flex-wrap: wrap;
    margin: 0;
    padding: 0;
    width: 100%;
    gap: 10px;

    .tag-item {
      display: flex;
      height: 51px;

      @media #{var.$small-s} {
        justify-content: center;
        align-items: center;
      }

      &__content {
        display: flex;
        align-items: center;

        i {
          cursor: pointer;
          margin-left: 10px;
          color: var.$red-1;
        }

        .accent {
          text-transform: capitalize;
        }
      }
    }
  }
}
</style>
