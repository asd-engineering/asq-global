<template>
  <div class="highlighted-dashboard">
    <h1 class="highlighted-dashboard__locations-title">
      {{ $t('home.hero.highlighted_locations') }}
    </h1>
    <h2 class="highlighted-dashboard__locations-description">
      {{ $t('admin.highlighted.description') }}
    </h2>
    <div class="highlighted-dashboard__add">
      <WMButton
        class="highlighted-dashboard__add-button"
        icon-class-name="fa-solid fa-circle-plus fa-lg"
        @click="onCardModalOpened"
      >
        <span style="margin-left: 5px">{{
          $t('admin.highlighted.add_new_button_text')
        }}</span>
      </WMButton>
    </div>
    <div class="highlighted-dashboard__locations-list">
      <draggable
        v-model="topSpaces"
        v-bind="{ group: 'space-cards' }"
        class="draggable-container"
        @end="onDragEnd"
      >
        <SpaceCard
          v-for="(space, i) of topSpaces"
          :key="i"
          :space="space"
          :show-city-name="true"
        >
          <template #adminIcon>
            <i
              class="fa-solid fa-trash space-card__remove"
              @click="onSpaceCardRemove(space.spaceId)"
            />
          </template>
        </SpaceCard>
      </draggable>
    </div>
    <SaveFooter
      :on-revert="onRevertChanges"
      :on-save="onSaveChanges"
      :is-changed="hasChanges"
      :is-saved="isSaved"
      :on-close="onFooterClose"
      :page="'admin.highlighted'"
    />
    <WMModal
      v-model="cardModalOpened"
      class="new-card-modal"
      @close="onModalClose"
    >
      <p class="new-card-modal__title">
        {{ $t('admin.highlighted.modal.title') }}
      </p>
      <WMSelect
        v-model="selectedSpaceId"
        class="new-card-modal__space-selector"
        inline
        :dropdown-data="availableSpaces"
        :placeholder="$t('admin.highlighted.modal.select_space')"
      />
      <WMButton
        class="new-card-modal__add-button"
        icon-class-name="fa-solid fa-circle-plus fa-lg"
        @click="onNewTopAdded"
      >
        <span style="margin-left: 5px">{{
          $t('admin.highlighted.add_new_button_text')
        }}</span>
      </WMButton>
    </WMModal>
  </div>
</template>

<script lang="ts">
import { defineComponent, reactive, ref } from '@vue/composition-api';
import {
  useGetTopSpacesQuery,
  useEditTopSpacesMutation,
  useGetAllActiveSpacesQuery,
  SpaceBookingType,
  GetAllActiveSpacesQuery,
  GetAllActiveSpacesQueryVariables,
  GetTopSpacesQuery,
  GetTopSpacesQueryVariables,
  EditTopSpacesMutation,
  EditTopSpacesMutationVariables
} from '@/generated-types/graphql.types';
import SpaceCard from '@/Search/components/SpaceCard.vue';
import draggable from 'vuedraggable';
import SaveFooter from '@/pages/profile/components/SaveFooter.vue';
import { Nullable } from '@/typings/global';
import { ApolloQueryResult } from 'apollo-client/core/types';
import {
  UseQueryReturn,
  UseQueryOptions
} from '@vue/apollo-composable/dist/useQuery';
import { UseMutationReturn } from '@vue/apollo-composable/dist/useMutation';

type SpaceType = {
  images: string[];
  bookingType: SpaceBookingType;
  label: string;
  venueName: string;
  activities: number[];
  spaceName: string;
  spaceUrl: string;
  value: number;
  internalName: string;
  halfDayPrice: number;
  spaceSize: number;
  isAfterpayAllowed: boolean;
  attendees: { minGuests: number; maxGuests: number };
  cityName: string;
  cityUrl: string;
};

export default defineComponent({
  name: 'HighlightedDashboard',
  components: {
    draggable,
    SaveFooter,
    SpaceCard
  },
  setup() {
    const cardModalOpened = ref<boolean>(false);
    const {
      onResult: onTopSpacesResult
    }: UseQueryReturn<GetTopSpacesQuery, GetTopSpacesQueryVariables> =
      useGetTopSpacesQuery();

    const allActiveSpacesQueryOptions = reactive<
      UseQueryOptions<GetAllActiveSpacesQuery, GetAllActiveSpacesQueryVariables>
    >({
      enabled: cardModalOpened.value,
      fetchPolicy: 'cache-and-network'
    });
    const {
      onResult: onActiveSpacesResult,
      refetch: refetchAllActiveSpaces
    }: UseQueryReturn<
      GetAllActiveSpacesQuery,
      GetAllActiveSpacesQueryVariables
    > = useGetAllActiveSpacesQuery(allActiveSpacesQueryOptions);

    const {
      mutate: editTopSpaces
    }: UseMutationReturn<
      EditTopSpacesMutation,
      EditTopSpacesMutationVariables
    > = useEditTopSpacesMutation();
    const topSpaces = ref<SpaceType[]>([]);
    const availableSpaces = ref<SpaceType[]>([]);
    const isSpaceCardsArrayChanged = ref<boolean>(false);
    const isSpaceCardChangesSaved = ref<boolean>(false);
    const initialSpacesArray = ref<SpaceType[]>([]);
    const selectedSpaceId = ref<Nullable<number>>(null);

    /**
     * @description
     * Watcher of the useGetAllActiveSpacesQuery.
     * If the results are still loading, do nothing.
     * When the results are loaded from the server, the modal is opened.
     * Waiting for the server results is necessary to properly set the slots of the Select.vue in the modal.
     */
    onActiveSpacesResult(
      (result: ApolloQueryResult<GetAllActiveSpacesQuery>) => {
        if (result.loading) return;

        const topsSpacesIds = topSpaces.value.map(space => space.spaceId);
        availableSpaces.value = result.data.get_all_active_spaces
          .map(space => {
            return {
              images: space.space_images.map(image => image && image.image_url),
              bookingType: space.space_booking_type,
              label: `${space.venue.venue_name} - ${space.internal_name}`,
              venueName: space.venue.venue_name,
              activities: space.space_categories.map(
                category => category && category.category_id
              ),
              spaceName: space.space_name,
              spaceUrl: space.space_url,
              value: space.space_id,
              internalName: space.internal_name,
              halfDayPrice: space.half_day_price,
              spaceSize: space.space_size,
              isAfterpayAllowed: space.is_afterpay_allowed,
              attendees: {
                minGuests: space.min_guests,
                maxGuests: space.max_guests
              },
              cityName: space.venue.venue_geo.city.seo_entity_name,
              cityUrl: space.venue.venue_geo.city.seo_entity_slug
            };
          })
          .filter(space => !topsSpacesIds.includes(space.value));

        cardModalOpened.value = true;
      }
    );

    onTopSpacesResult((result: ApolloQueryResult<GetTopSpacesQuery>) => {
      topSpaces.value = result.data.get_top_spaces.map(space => {
        return {
          images: space.space_images.map(image => image && image.image_url),
          bookingType: space.space_booking_type,
          venueName: space.venue.venue_name,
          features: space.space_features.map(el => el.feature_id),
          activities: space.space_categories.map(
            category => category && category.category_id
          ),
          spaceName: space.space_name,
          spaceUrl: space.space_url,
          spaceId: space.space_id,
          internalName: space.internal_name,
          halfDayPrice: space.half_day_price,
          spaceSize: space.space_size,
          isAfterpayAllowed: space.is_afterpay_allowed,
          attendees: {
            minGuests: space.min_guests,
            maxGuests: space.max_guests
          },
          cityName: space.venue.venue_geo.city.seo_entity_name,
          cityUrl: space.venue.venue_geo.city.seo_entity_slug,
          isHighlighted: space.is_highlighted
        };
      });

      initialSpacesArray.value = [...topSpaces.value]; // copy array
    });

    /**
     * Remove the space card from the topSpaces array and trigger the footer buttons
     * @param spaceId number
     */
    const onSpaceCardRemove = (spaceId: number): void => {
      topSpaces.value = topSpaces.value?.filter(
        space => space.spaceId !== spaceId
      );
      isSpaceCardsArrayChanged.value =
        initialSpacesArray.value !== topSpaces.value;
    };

    /**
     * Check if there are changes in space cards order
     */
    const hasChanges = (): boolean => {
      return isSpaceCardsArrayChanged.value;
    };

    /**
     * Save new space cards order and refetch the available spaces list
     */
    const onSaveChanges = (): void => {
      const mutationInput = topSpaces.value?.map((space, i) => {
        return {
          space_id: space.spaceId,
          rank: i
        };
      });

      editTopSpaces({
        input: mutationInput
      })
        .then(() => {
          initialSpacesArray.value = [...topSpaces.value]; // copy array
          isSpaceCardsArrayChanged.value = false;
          isSpaceCardChangesSaved.value = true;
        })
        .catch(({ graphQLErrors }) => {
          console.log(graphQLErrors);
        });
    };

    /**
     * Revert space cards order to the initial state
     */
    const onRevertChanges = (): void => {
      topSpaces.value = [...initialSpacesArray.value]; // copy array
      isSpaceCardsArrayChanged.value = false;
    };

    /**
     * Define if topSpaces array was changed after the drag action end
     */
    const onDragEnd = (): void => {
      isSpaceCardsArrayChanged.value =
        initialSpacesArray.value !== topSpaces.value;
    };

    /**
     * Show footer success message after successful mutation call
     */
    const isSaved = (): boolean => {
      return isSpaceCardChangesSaved.value;
    };

    /**
     * Hide footer success message after closing the footer
     */
    const onFooterClose = (): void => {
      isSpaceCardChangesSaved.value = false;
    };

    /**
     * When the new space is added in the modal, close the modal and trigger the footer buttons
     */
    const onNewTopAdded = (): void => {
      const selectedSpace = availableSpaces.value.find(
        space => space.value === selectedSpaceId.value
      );

      if (!selectedSpace) return;
      topSpaces.value?.push({ ...selectedSpace, spaceId: selectedSpace.value });
      isSpaceCardChangesSaved.value = false;
      cardModalOpened.value = false;
      isSpaceCardsArrayChanged.value = true;
    };

    /**
     * Drop the selected space id when the modal is closed
     */
    const onModalClose = (): void => {
      selectedSpaceId.value = null;
    };

    /**
     * @description
     * On the click of the add top space icon, the available active spaces are requested from the server
     * (see onActiveSpacesResult).
     */
    const onCardModalOpened = (): void => {
      allActiveSpacesQueryOptions.enabled = true;
      refetchAllActiveSpaces();
    };

    return {
      availableSpaces,
      cardModalOpened,
      selectedSpaceId,
      topSpaces,
      hasChanges,
      isSaved,
      onCardModalOpened,
      onDragEnd,
      onFooterClose,
      onModalClose,
      onNewTopAdded,
      onRevertChanges,
      onSaveChanges,
      onSpaceCardRemove
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.highlighted-dashboard {
  margin: 30px 0 50px 0;

  .new-card-modal {
    &__title {
      @include mixins.font-28px-38lh-Black;
      margin: 20px;
    }

    &__add-button {
      margin-top: 20px;
    }

    &__space-selector {
      width: 80%;
    }
  }

  &__add {
    display: flex;
    align-items: center;
    justify-content: center;
    margin-top: 20px;
  }

  &__locations-title {
    text-align: center;
    @include mixins.font-28px-38lh-Black;
  }

  &__locations-description {
    text-align: center;
    margin-top: 20px;
    @include mixins.font-20px-26lh-Regular;
  }

  &__locations-list {
    margin-top: 30px;

    .draggable-container {
      display: flex;
      flex-direction: row;
      flex-wrap: wrap;
      justify-content: center;
      align-items: center;

      .space-card {
        width: 250px;
        padding: 0 20px;
        margin: 0 4px;
        border: var.$border-1-dark-3;
        height: 420px;
        position: relative;

        &__remove {
          position: absolute;
          color: var.$red-1;
          top: 5px;
          right: 5px;
          cursor: pointer;
        }

        h3 {
          min-height: 80px;
        }
      }

      &__venue {
        min-height: 95px;
      }

      &-info {
        min-height: 60px;
      }
    }
  }
}
</style>
