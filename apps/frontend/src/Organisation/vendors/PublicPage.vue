<template>
  <main class="collection-page">
    <div id="collection-page-form" class="collection-page-form">
      <AvatarEditor
        :id="form.state.id"
        v-model="form.state.logo"
        class="logo-uploader"
        image-type="organisation"
        :memorizable="isImageSaving"
        @validated="uploadValidated"
        @memorized="imageSaved"
      />
      <p v-if="form.errors.logo" class="error">
        {{ form.errors.logo }}
      </p>
      <div class="collection-page__name">
        <WMInput
          id="collectionName"
          v-model="form.state.name"
          :max-length="100"
          placeholder="Company name"
          required
          :label="$t('organisation.editing_page.company_name_label')"
          :error="form.errors.name"
        />
        <router-link
          :target="'_blank'"
          :to="
            useGetLocalizedPath(
              `${OrganisationRoutes.ORGANISATION}${form.state.slug}`
            )
          "
        >
          <WMButton
            data-gtm="collection_page_preview_button"
            class="sign-up--role-select"
            color="accent"
            small
            :disabled="!isPreviewAvailable"
            icon-class-name="fa-solid fa-eye fa-xs"
          >
            <span style="margin-left: 5px">{{
              $t('space.side_actions.button_label_preview')
            }}</span>
          </WMButton>
        </router-link>
      </div>
      <span v-if="!isPreviewAvailable" class="collection-page__preview-tip">{{
        $t('organisation.editing_page.preview_tip')
      }}</span>
      <SocialNetworksEdit
        :items="form.state.socialMedia"
        :social-media="form.state.socialMedia"
        :website="form.state.website"
        @update="socialMediaUpdate"
      />
      <WMTextArea
        v-model="form.state.aboutUs"
        data-gtm="collection_page_social_about_us_input"
        class="form-input-block"
        :label="$t('organisation.editing_page.about_us')"
        :placeholder="
          $t('organisation.editing_page.about_us_placeholder')
        "
        :rows="5"
        :max-length="aboutUsTextLimit"
        @input="handleInput('about')"
      />
      <span class="remaining-symbols">{{
        $t('chat.input.remaining_symbols', { count: remainingAboutUsSymbols })
      }}</span>
      <WMTextArea
        v-model="form.state.promo"
        data-gtm="collection_page_social_promo_text_input"
        class="form-input-block"
        :label="$t('organisation.editing_page.promo_text')"
        :placeholder="
          $t('organisation.editing_page.promo_text_placeholder')
        "
        :rows="10"
        :max-length="promoTextLimit"
        @input="handleInput('promo')"
      />
      <span class="remaining-symbols">{{
        $t('chat.input.remaining_symbols', { count: remainingPromoTextSymbols })
      }}</span>
      <div class="form-activation">
        <WMButton
          :color="form.state.isActivated ? 'danger' : 'primary'"
          icon-class-name="fa-solid fa-check fa-lg"
          @click="onActivationButtonClick"
        >
          <span style="margin-left: 5px">{{
            $tc('space.activation_button', +form.state.isActivated)
          }}</span>
        </WMButton>
      </div>
    </div>
    <SaveFooter
      :on-save="onSaveChanges"
      :on-close="onClose"
      :is-changed="isFormChanged"
      :is-saved="isChangesSaved"
      :on-revert="onRevert"
    />
  </main>
</template>

<script lang="ts">
import {
  defineComponent,
  ref,
  computed,
  watch,
  SetupContext
} from '@vue/composition-api';
import AvatarEditor from '@/Account/components/AvatarEditor.vue';
import SaveFooter from '@/pages/profile/components/SaveFooter.vue';
import SocialNetworksEdit from '@/Organisation/components/SocialNetworksEdit.vue';
import {
  useGetUserOrganisationCollectionQuery,
  useCreateCollectionMutation,
  useUpdateCollectionMutation,
  UpdateCollectionDocument,
  GetUserOrganisationCollectionQuery,
  GetUserOrganisationCollectionQueryVariables,
  CreateCollectionMutation,
  CreateCollectionMutationVariables,
  UpdateCollectionMutation,
  UpdateCollectionMutationVariables,
  Collection
} from '@/generated-types/graphql.types';
import { getOperationName } from 'apollo-link';
import { useGetLocalizedPath } from '@/util/globalHelpers';
import { UseQueryReturn } from '@vue/apollo-composable/dist/useQuery';
import { UseMutationReturn } from '@vue/apollo-composable/dist/useMutation';
import { PublicPageForm } from '@/Organisation/organisation.forms';
import { OrganisationRoutes } from '@/Organisation/organisation.const';
import { Undefined } from '@/typings/global';
import { useToast } from 'vue-toastification/composition';

export default defineComponent({
  components: {
    AvatarEditor,
    SaveFooter,
    SocialNetworksEdit
  },
  setup(_: any, context: SetupContext) {
    const { root } = context;
    const toast = useToast();
    const isUpdated = ref<boolean>(false);
    const isPreviewAvailable = ref<boolean>(false);
    const isImageSaving = ref<boolean>(true);
    const form = new PublicPageForm();
    const aboutUsTextLimit = 500;
    // TODO: Remaining symbols logic seems to be duplicated in many components. Consider moving it to WMTextArea
    const remainingAboutUsSymbols = computed<number>({
      get() {
        return form.state.value.aboutUs
          ? aboutUsTextLimit - form.state.value.aboutUs.length
          : aboutUsTextLimit;
      },
      set(value: number) {
        return value;
      }
    });
    const promoTextLimit = 1000;
    const remainingPromoTextSymbols = computed<number>({
      get() {
        return form.state.value.promo
          ? promoTextLimit - form.state.value.promo.length
          : promoTextLimit;
      },
      set(value: number) {
        return value;
      }
    });

    const {
      result,
      refetch
    }: UseQueryReturn<
      GetUserOrganisationCollectionQuery,
      GetUserOrganisationCollectionQueryVariables
    // ignoring any errors on reading the collection details
    // (important for new users because they don't have a collection yet which would throw an error otherwise)
    > = useGetUserOrganisationCollectionQuery({ errorPolicy: 'ignore' });

    const {
      mutate: createNewCollection
    }: UseMutationReturn<
      CreateCollectionMutation,
      CreateCollectionMutationVariables
    > = useCreateCollectionMutation({});

    const {
      mutate: mutateCollection
    }: UseMutationReturn<
      UpdateCollectionMutation,
      UpdateCollectionMutationVariables
    > = useUpdateCollectionMutation({});

    watch(
      result,
      () => {
        if (!result?.value) {
          form.setInitialCompanyName();
          return;
        }

        const userCollection: Collection =
          result.value.get_user_organisation_collection;
        isPreviewAvailable.value = userCollection.has_public_page;
        form.fillState(userCollection);
      },
      { immediate: true }
    );

    /**
     * Callback for SocialNetworksEdit component.
     * It updates collection state with updated social media details.
     * @param data
     */
    const socialMediaUpdate = (data: {
      network: number;
      value: string;
    }): void => {
      const socialMedia = form.state.value.socialMedia.find(
        el => el.social_media_id === data.network
      );
      if (data.network === 100) {
        form.state.value.website = data.value;
      }
      if (!socialMedia && data.network) {
        form.state.value.socialMedia.push({
          social_media_id: data.network,
          social_media_link: data.value
        });
      } else if (!data.value) {
        form.state.value.socialMedia = form.state.value.socialMedia.filter(
          el => el.social_media_id !== data.network
        );
      } else {
        if (socialMedia) socialMedia.social_media_link = data.value;
      }
    };

    /**
     * Callback for AvatarEditor component errors.
     * @param err
     */
    const uploadValidated = (err: string): void => {
      if (err) {
        form.errors.logo = err;
      }
    };

    /**
     * Callback for AvatarEditor component.
     * It is called when image is saved on server.
     * It updates collection data with new image id and updates collection.
     * Runs only if collection is updated.
     * @param imageId
     */
    const imageSaved = (imageId: Undefined<number>): void => {
      if (!imageId) {
        isImageSaving.value = false;
      }
      form.errors.logo = '';
      form.state.value.logoId = imageId;
      if (form.state.value.id && imageId) {
        updateCollection();
      }
    };

    /**
     * Checks if form is changed compared to the form backup.
     */
    const isFormChanged = (): boolean => {
      return form.isStateChanged();
    };

    const onClose = (): void => {
      isUpdated.value = false;
    };

    const isChangesSaved = (): boolean => {
      return !isFormChanged() && isUpdated.value;
    };

    /**
     * Reverts form to the backup state and resets all errors.
     */
    const onRevert = (): void => {
      form.restoreState();
      form.resetErrors();
      isUpdated.value = false;
    };

    /**
     * Execute collection creation or update.
     * When only logo is changed during update process, mutateCollection is not called.
     * Immediately terminates process if logo is not uploaded with the scrolling to the logo uploader.
     */
    const onSaveChanges = (): Promise<void> | void => {
      if (!form.state.value.logo) {
        form.errors.logo = root
          .$t('organisation.errors.collection_logo.missing') as string;
        root.$scrollTo('#collection-page-form', 500, {
          offset: -100
        });
        return;
      }

      if (!form.state.value.name) {
        form.errors.name = root.$t('common.errors.required') as string;
        root.$scrollTo('#collectionName', 500, {
          offset: -100
        });
        return;
      }

      if (form.state.value.id) {
        if (form.isStateLogoChanged() && form.state.value.logo) {
          form.errors.logo = '';
          isImageSaving.value = true;
          return;
        } else {
          updateCollection();
        }
      } else {
        createCollection();
      }
    };

    const onActivationButtonClick = (): void => {
      form.toggleStateIsActivated();
    };

    /**
     * Callback for successful collection creation or update.
     * It sets isUpdated flag to true and refetches collection data.
     */
    const onSuccessfulSave = (): void => {
      isUpdated.value = true;
      refetch();
    };

    /**
     * Callback for unsuccessful collection creation or update.
     */
    const onUnsuccessfulSave = (): void => {
      root.$scrollTo('#collection-page-form', 500, {
        offset: -100
      });
      toast.error(root.$i18n.t('common.errors.something_wrong'));
    };

    /**
     * Main submit function for collection data editing
     */
    const updateCollection = async (): Promise<void> => {
      const input: UpdateCollectionMutationVariables['input'] = {
        collection_id: form.state.value.id,
        about_us: form.state.value.aboutUs,
        promo_text: form.state.value.promo,
        website: form.state.value.website,
        social_media: [],
        image_id: form.state.value.logoId,
        has_public_page: form.state.value.isActivated,
        name: form.state.value.name
      };

      const socialMedia = form.state.value.socialMedia;

      if (socialMedia) {
        input.social_media = socialMedia
          .filter(el => el.social_media_id !== 100)
          .map(el => ({
            social_media_id: el.social_media_id,
            social_media_link: el.social_media_link
          }));
      }

      if (form.state.value.logoId) {
        input.image_id = form.state.value.logoId;
      }

      mutateCollection(
        { input },
        {
          awaitRefetchQueries: true,
          refetchQueries: [getOperationName(UpdateCollectionDocument)!]
        }
      )
        .then(() => {
          onSuccessfulSave();
        })
        .catch(({ graphQLErrors: error }) => {
          onUnsuccessfulSave(error);
        });
    };

    /**
     * Main submit function for collection creation
     */
    const createCollection = async (): Promise<void> => {
      const input: CreateCollectionMutationVariables['input'] = {
        collection_id: form.state.value.id,
        about_us: form.state.value.aboutUs,
        promo_text: form.state.value.promo,
        website:
          form.state.value.socialMedia.find(el => el.social_media_id === 100)
            ?.social_media_link || null,
        social_media: form.state.value.socialMedia
          .filter(el => el.social_media_id !== 100)
          .map(el => ({
            social_media_id: el.social_media_id,
            social_media_link: el.social_media_link
          })),
        image_id: form.state.value.logoId,
        has_public_page: form.state.value.isActivated,
        name: form.state.value.name
      };

      createNewCollection({ input })
        .then(() => {
          onSuccessfulSave();
        })
        .catch(({ graphQLErrors: error }) => {
          onUnsuccessfulSave(error);
        });
    };

    /**
     * Handles input event for about us and promo text fields.
     * It updates remaining symbols counter.
     * @param type
     */
    const handleInput = (type: string): void => {
      if (type === 'about') {
        remainingAboutUsSymbols.value =
          aboutUsTextLimit - form.state.value.aboutUs.length;
      } else {
        remainingPromoTextSymbols.value =
          promoTextLimit - form.state.value.promo.length;
      }
    };

    return {
      aboutUsTextLimit,
      form,
      isImageSaving,
      isPreviewAvailable,
      promoTextLimit,
      remainingAboutUsSymbols,
      remainingPromoTextSymbols,
      OrganisationRoutes,
      handleInput,
      imageSaved,
      isChangesSaved,
      isFormChanged,
      onActivationButtonClick,
      onClose,
      onRevert,
      onSaveChanges,
      socialMediaUpdate,
      uploadValidated,
      useGetLocalizedPath
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.collection-page {
  &-form {
    &__logo {
      display: flex;
      margin-bottom: 30px;
      img {
        width: 50%;
        height: auto;
        margin: auto;
      }
    }

    .remaining-symbols {
      display: flex;
      margin-bottom: 20px;
      font-style: italic;
      color: var.$dark-3;
    }
  }

  &__preview-tip {
    width: 100%;
    display: block;
    text-align: center;
    margin-top: 10px;
    color: var.$dark-3;
  }

  &__name {
    border-bottom: var.$border-1-dark-3;
    padding: 15px 0;
    display: flex;
    justify-content: space-between;
    align-items: center;

    .form-input {
      width: 70%;
    }
  }
  .form-input-block {
    margin-bottom: 12px;
  }
  .form-activation {
    display: flex;
    justify-content: center;
  }
  .error {
    color: var.$red-1;
    margin: 15px 0;
  }
}
</style>
