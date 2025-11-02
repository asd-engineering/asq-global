<template>
  <div v-if="loading" class="space-card--loading">
    <div class="space-card--loading__image" />
    <div class="space-card--loading__description">
      <div class="space-card--loading__info" />
      <div class="space-card--loading__title" />
    </div>
  </div>
  <div
    v-else
    :data-venue="space && space.venueId"
    :class="['space-card', { highlighted: highlighted }]"
    @mouseover="$emit('highlightMapMarker', space.venueId)"
    @mouseleave="$emit('highlightMapMarker', undefined)"
  >
    <div class="slot-container">
      <slot name="adminIcon"></slot>
    </div>
    <div class="space-card-main-content">
      <router-link
        :to="{
          path: useGetLocalizedPath(`${SpaceRoutes.SPACE}${space.spaceUrl}`),
          query: {
            slotEnd: $route.query.slotTo,
            slotStart: $route.query.slotFrom,
            attendees: $route.query.attendees || undefined
          }
        }"
        :target="linkTarget"
      >
        <span
          class="space-card__venue"
          @mouseover="onSpaceNameHover(true)"
          @mouseleave="onSpaceNameHover(false)"
        >
          <span v-if="isOnSpaceNameHover">{{ spaceName }}</span>
          <span v-else>{{ spaceName | truncate(50, '...') }}</span>
          <i
            v-if="'isFavorite' in space"
            :class="`fa-sharp fa-${
              isSpaceFavorite ? 'solid' : 'regular'
            } fa-heart img-favorite `"
            @click.prevent="handleClickOnFavorite"
          ></i>
        </span>
        <div class="space-card-images">
          <SpaceCardBadges :space="space" />
          <vueper-slides
            v-if="space && space.images && space.images.length"
            :slide-ratio="1 / 1.5"
            class="no-shadow"
            :autoplay="false"
            :bullets="false"
            :fade="true"
            :arrows="true"
            :fractions="true"
            :lazy="true"
            :touchable="false"
          >
            <template #arrow-left>
              <i
                class="fa-solid fa-chevron-left fa-sm space-card-images__arrow"
                @click.prevent
              />
            </template>

            <template #arrow-right>
              <i
                class="fa-solid fa-chevron-right space-card-images__arrow"
                @click.prevent
              />
            </template>
            <vueper-slide
              v-for="(photo, i) in space.images"
              id="image"
              :key="i"
              v-observe-visibility="{
                callback: backgroundVisibilityChanged
              }"
              :class="{ lazy: i === 0 && lazyClass }"
              :lazyloaded="i > 0"
              :image="
                optimizeImage(
                  `${photo}?tr=w-${$mq.phone ? 260 : 330},h-${
                    $mq.phone ? 180 : 185
                  },c-at_least`
                )
              "
              :style="{
                'min-width': '290px',
                'min-height': '192px'
              }"
            />
          </vueper-slides>
          <div v-else class="space-card__image-placeholder" />
          <span v-if="space.isNew" class="stripe">{{
            $t('space.card.new_space_badge_title')
          }}</span>
          <OrganisationRating
            v-if="space.organisationRating"
            :organisation-rating="space.organisationRating"
            :status-text="false"
            on-search
          />
        </div>
      </router-link>
    </div>
    <div class="space-card-info">
      <div class="space-card-info__price">
        <i class="fa-solid fa-euro-sign fa-sm"></i>
        <p>{{ $t('filter.label_price_from_raw') }} {{ space.halfDayPrice }}</p>
      </div>
      <div class="space-card-info__size">
        <i class="fa-solid fa-ruler-triangle fa-sm"></i>
        <p>
          {{ $t('customer.space.details.space_size.label') }}
          {{ $tc('customer.space.details.space_size.size', space.spaceSize) }}
        </p>
      </div>
      <div class="space-card-info__guests">
        <i class="fa-solid fa-people fa-sm"></i>
        <p>
          {{ $t('filter.label_guests') }}
          {{ space.attendees.minGuests || '2' }} -
          {{ space.attendees.maxGuests || '??' }}
        </p>
      </div>
      <div v-if="showCityName" class="space-card-info__city">
        <i class="fa-solid fa-city fa-sm"></i>
        <router-link
          v-if="space.cityUrl"
          class="link-underline"
          :to="useGetLocalizedPath(`${GeoPagesRoutes.CITIES}${space.cityUrl}`)"
          target="_blank"
        >
          <p>{{ space.cityName }}</p>
        </router-link>
        <p v-else>{{ space.cityName }}</p>
      </div>
      <div class="space-card-info__activities">
        <i class="fa-solid fa-wave-pulse fa-sm"></i>
        <button
          @click="activitiesPopoverVisible = !activitiesPopoverVisible"
          @mouseenter="activitiesPopoverVisible = true"
          @mouseleave="activitiesPopoverVisible = false"
        >
          <span>{{ $t('filter.label_supported_activities') }}</span>
        </button>
        <div
          v-if="activitiesPopoverVisible && activities.length > 0"
          class="space-card-info__activities__popover"
        >
          <ul>
            <li v-for="activity in activities" :key="activity.value">
              {{ activity.label }}
            </li>
          </ul>
        </div>
      </div>
      <div
        v-if="space.bookingType === BookingType.Direct"
        class="space-card-info__instant"
      >
        <i class="fa-solid fa-bolt-lightning fa-sm"></i>
        <p>
          {{ $t('space.card.direct_booking_badge_title') }}
        </p>
      </div>
    </div>
  </div>
</template>

<script lang="ts">
import {
  defineComponent,
  computed,
  ref,
  SetupContext,
  onMounted
} from '@vue/composition-api';
import {
  useSpaceCategoriesQuery,
  SpaceCategoriesQuery,
  SpaceCategoriesQueryVariables,
  BookingType2 as BookingType,
  useAddFavoriteSpaceMutation,
  useRemoveFavoriteSpaceMutation,
  UserRoleState
} from '@/generated-types/graphql.types';
import { SpaceCard } from '@/Search/search.types';
import groupBy from 'lodash/groupBy';
import { useGetLocalizedPath } from '@/util/globalHelpers';
import OrganisationRating from '@/components/OrganisationRating.vue';
import SpaceCardBadges from '@/Space/components/SpaceCardBadges.vue';
import { UseQueryReturn } from '@vue/apollo-composable/dist/useQuery';
import { SpaceRoutes } from '@/Space/space.const';
import { GeoPagesRoutes } from '@/GeoPages/geopages.const';
import {
  optimizeImage,
  backgroundVisibilityChanged
} from '@/util/globalHelpers';
import {
  useUserDetailsCompleted,
  UseUserDetailsCompletedType
} from '@/shared/composables/useUserDetailsCompleted';
import {
  PRE_SAVE_ACTION_TYPES,
  preSaveAction,
  resetPreSaveAction
} from '@/util/preSaveActions';
import { getItemLocalStorage, saveCurrentPath } from '@/util/utils';
import { useToast } from 'vue-toastification/composition';

export default defineComponent({
  components: {
    OrganisationRating,
    SpaceCardBadges
  },
  props: {
    space: {
      type: Object as () => SpaceCard,
      default: () => ({} as SpaceCard)
    },
    loading: {
      type: Boolean,
      default: false
    },
    showCityName: {
      type: Boolean,
      default: false
    },
    highlighted: {
      type: Boolean,
      default: false
    },
    lazyClass: {
      type: Boolean,
      default: false
    }
  },
  setup(props: any, context: SetupContext) {
    const { root } = context;
    const toast = useToast();

    const user = computed<any>(() => globalThis.$store.getters['$_app/user']);
    const isSpaceFavorite = ref<boolean>(
      props.space ? props.space.isFavorite : false
    );
    const { performAccountFlowAction }: UseUserDetailsCompletedType =
      useUserDetailsCompleted(root);
    const {
      result: categoriesResult
    }: UseQueryReturn<SpaceCategoriesQuery, SpaceCategoriesQueryVariables> =
      useSpaceCategoriesQuery({
        clientId: 'legacy'
      });
    const categories = computed(() =>
      groupBy(
        categoriesResult?.value?.spaceCategories,
        item => item?.categoryId
      )
    );
    const linkTarget = computed(() =>
      globalThis.Cypress ? '_self' : '_blank'
    );
    const { mutate: addFavoriteSpace } = useAddFavoriteSpaceMutation({});
    const { mutate: removeFavoriteSpace } = useRemoveFavoriteSpaceMutation({});

    const isOnSpaceNameHover = ref<boolean>(false);
    const activitiesPopoverVisible = ref<boolean>(false);

    const activities = computed(() => {
      if (!props.space.activities)
        return [] as { value: number; label: string }[];

      return props.space.activities
        .filter(Boolean)
        .map((activityId: number) => {
          const activityTitle: string =
            activityId && categories.value[activityId]?.[0]?.categoryName
              ? root.$i18n
                  .t(
                    `filter.activity.${categories.value[activityId]?.[0]?.categoryName}.title`
                  ) as string
              : '';
          return {
            value: activityId,
            label: activityTitle
          };
        }) as { value: number; label: string }[];
    });

    const handleClickOnFavorite = () => {
      if (performAccountFlowAction.value && !user.value) {
        preSaveAction({
          type: PRE_SAVE_ACTION_TYPES.SPACE_ID,
          spaceId: props.space.spaceId
        });
        saveCurrentPath(root.$route.fullPath.slice(1));
        performAccountFlowAction.value(UserRoleState.Booker);
        return;
      }
      makeAction();
    };

    const makeAction = (preSaved?: boolean): void => {
      if (preSaved && props.space.isFavorite) return;
      const spaceId = props.space.spaceId;
      (isSpaceFavorite.value
        ? removeFavoriteSpace({ spaceId })
        : addFavoriteSpace({ spaceId })
      )
        .then(() => {
          isSpaceFavorite.value = !isSpaceFavorite.value;
        })
        .catch(() => {
          toast.error(root.$i18n.t('favorites.error'));
        });
    };

    const spaceName = computed(
      () => `${props.space.venueName} - ${props.space?.internalName}`
    );

    onMounted(() => {
      const preSavedType = localStorage.getItem('preSavedType');
      let preSavedSpaceId = getItemLocalStorage('preSavedSpaceId');
      if (
        props.space &&
        preSavedSpaceId === props.space.spaceId &&
        preSavedType &&
        preSavedType === PRE_SAVE_ACTION_TYPES.SPACE_ID
      ) {
        makeAction(true);
        resetPreSaveAction();
      }
    });

    /**
     * On space name hover. Show truncated name if space name is too long.
     */
    const onSpaceNameHover = (isHover: boolean): void => {
      isOnSpaceNameHover.value = isHover;
    };

    return {
      activities,
      activitiesPopoverVisible,
      categories,
      isOnSpaceNameHover,
      isSpaceFavorite,
      linkTarget,
      spaceName,
      BookingType,
      GeoPagesRoutes,
      SpaceRoutes,
      backgroundVisibilityChanged,
      handleClickOnFavorite,
      makeAction,
      onSpaceNameHover,
      optimizeImage,
      useGetLocalizedPath
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

@-webkit-keyframes pulse {
  0% {
    -webkit-box-shadow: 0 0 0 0 var.$blue-3;
  }
  70% {
    -webkit-box-shadow: 0 0 0 10px var.$blue-3;
  }
  100% {
    -webkit-box-shadow: 0 0 0 0 var.$blue-3;
  }
}
@keyframes pulse {
  0% {
    -moz-box-shadow: 0 0 0 0 var.$blue-3;
    box-shadow: 0 0 0 0 var.$blue-3;
  }
  70% {
    -moz-box-shadow: 0 0 0 10px rgba(204, 169, 44, 0);
    box-shadow: 0 0 0 10px rgba(204, 169, 44, 0);
  }
  100% {
    -moz-box-shadow: 0 0 0 0 rgba(204, 169, 44, 0);
    box-shadow: 0 0 0 0 rgba(204, 169, 44, 0);
  }
}

.space-card {
  width: 100%;
  position: relative;
  border-radius: 5px;
  box-shadow: var.$shadow-dark-7;
  padding: 10px 10px 20px;
  height: fit-content;

  @media #{var.$small} {
    width: auto;
  }

  &.highlighted {
    background: var.$blue-4;
    animation: pulse 2s infinite;
  }

  &-main-content {
    .link-underline {
      cursor: pointer;
    }
  }

  .lazy {
    background-image: none !important;
    background-color: var.$white;
  }
  .vueperslide--loading {
    background-image: none !important;
    background-color: var.$white;
  }

  &--loading {
    &__title,
    &__info {
      background: var.$white;
      height: 12px;
    }
    &__title {
      margin-top: 8px;
      margin-right: 25%;
    }
    &__info {
      margin-top: 14px;
      margin-right: 40%;
    }
    &__image {
      padding-top: 66.66667%;
      animation-duration: 15s;
      animation-fill-mode: forwards;
      animation-iteration-count: infinite;
      animation-name: placeHolderShimmer;
      animation-timing-function: linear;
      background: var.$white;
      background: linear-gradient(
        122.87deg,
        var.$white 0%,
        rgba(188, 188, 188, 0.464088) 35.17%,
        var.$white 99.48%
      );
      background-size: 1000% 100%;
      position: relative;
    }
  }

  @keyframes placeHolderShimmer {
    0% {
      background-position: -500% 0;
    }
    100% {
      background-position: 500% 0;
    }
  }

  &-images {
    position: relative;
    overflow: hidden;
    transition: 0.4s ease-in-out;

    @media #{var.$small} {
      width: 100%;
    }

    &__arrow {
      opacity: 0;
      transition: opacity 200ms;
      color: var.$white;
      font-size: 26px;
      display: flex;
      height: 28px;
      align-items: center;

      @media #{var.$small} {
        opacity: 1;
      }
    }
    &:hover {
      transform: scale(1.02);
      box-shadow: 0 10px 10px rgba(0, 0, 0, 0.18);
    }
    &:hover &__arrow {
      opacity: 1;
    }

    .stripe {
      text-align: center;
      position: absolute;
      bottom: 70px;
      left: 30px;
      z-index: 7;
      transform: translate(-50%, 50%) rotate(45deg);
      transform-origin: left bottom;
      background-color: var.$blue-1;
      color: var.$white;
      padding: 5px 40px;
      font-size: 12px;
      white-space: nowrap;
      box-shadow: 2px 2px 5px rgba(0, 0, 0, 0.3);
    }
  }
  &__image-placeholder {
    padding-top: 66.66667%;
    height: 100%;
    background-image: url('/img/common/placeholder-image.png');
    background-size: cover;
  }

  &-info {
    @include mixins.font-12px-16lh-Regular;
    display: grid;
    align-items: center;
    grid-template-columns: repeat(2, 1fr);
    grid-template-rows: repeat(2, 1fr);
    grid-column-gap: 10px;
    margin-top: 10px;
    color: var.$dark-6;
    grid-row-gap: 10px;

    &__price,
    &__size,
    &__instant,
    &__city,
    &__activities,
    &__guests {
      position: relative;
      @include mixins.flex-center-start;
      gap: 10px;

      i {
        width: 10px;
      }

      button {
        height: auto;
        width: 100%;
        padding: 0;
        font-size: inherit;
        color: var.$dark-6;
        background: transparent;
        border-color: transparent;
        text-align: start;
        cursor: pointer;
      }

      &__popover {
        position: absolute;
        border: var.$border-1-dark-3;
        border-radius: 5px;
        padding: 20px;
        background: var.$white;
        top: 35px;
        z-index: 90;
        min-width: 60px;
      }
    }
  }

  &__venue {
    display: flex;
    min-height: 82px;
    width: 100%;
    justify-content: center;
    align-items: center;
    @include mixins.font-18px-24lh-Regular;
    font-weight: 500;
    padding: 10px 0 4px;
    margin-bottom: 10px;
    text-align: center;

    span {
      word-break: break-word;
    }
    .img-favorite {
      position: absolute;
      padding: 12px 10px 12px 20px;
      top: 0;
      right: 0;
      transition: color 0.3s;
      &:hover {
        color: var.$red-1;
      }
      &.fa-solid {
        color: var.$red-1;
      }
    }
  }
}
</style>
