<template>
  <div class="section section-hero">
    <div class="venue-photos-row">
      <div class="venue-photos-col venue-photos-col-1">
        <div
          v-if="$mq && !$mq.desktop"
          class="space-carousel"
          :style="{ height: $mq.phone ? '300px' : '400px' }"
        >
          <vueper-slides
            class="no-shadow"
            :visible-slides="1"
            :bullets="false"
            :gap="3"
            :slide-ratio="1 / 4"
            :dragging-distance="200"
          >
            <vueper-slide
              v-for="(slide, i) in images"
              :key="i"
              :image="
                optimizeImage(
                  `${slide.image_url}/tr:w-${
                    $mq.mini ? 400 : $mq.tablet ? 800 : 600
                  }`
                )
              "
            />
          </vueper-slides>
        </div>
        <div v-else class="venue-photo venue-photo-large">
          <div
            class="venue-photo-image"
            :style="{
              backgroundImage: images.length
                ? `url(${optimizeImage(
                    `${images[0].image_url}?tr=w-859,h-644`
                  )})`
                : 'url(/img/common/placeholder-image.png)'
            }"
            @click="images.length ? $emit('show-images') : false"
          />
        </div>
        <WMButton
          v-if="showSharingButton"
          data-gtm="social_share_button"
          class="section-hero__btn-button"
          small
          :style="{ top: isSpace ? '-120px' : '-90px' }"
          color="accent"
          :disabled="(venue && !venue.is_active) || (space && !space.is_active)"
          :icon-class-name="`fa-solid fa-share fa-${
            $mq && $mq.phone ? 'ml' : 'xs'
          }`"
          @click="showSharingModal = true"
        >
          <span style="margin-left: 5px">{{ $t('common.share') }}</span>
        </WMButton>
        <WMButton
          v-if="isSpace"
          data-gtm="favorites_button"
          :class="['section-hero__btn-button', { selected: isSpaceFavorite }]"
          small
          :style="{ top: '-120px' }"
          color="accent"
          :disabled="space && !space.is_active"
          :icon-class-name="`fa-sharp fa-${
            isSpaceFavorite ? 'solid' : 'regular'
          } fa-heart fa-${$mq && $mq.phone ? 'ml' : 'xs'}`"
          @click="handleClickOnFavorite"
        >
          <span style="margin-left: 5px">{{
            isSpaceFavorite
              ? $t('favorites.buttons.remove_from_favorites')
              : $t('favorites.buttons.add_to_favorites')
          }}</span>
        </WMButton>
      </div>
      <div v-if="images.length > 1" class="venue-photos-col venue-photos-col-2">
        <div v-if="images[1]" class="venue-photo venue-photo-small">
          <div
            class="venue-photo-image"
            :style="{
              backgroundImage: images[1]
                ? `url(${optimizeImage(
                    `${images[1].image_url}?tr=w-422,h-240`
                  )})`
                : 'url(/img/common/placeholder-image.png)'
            }"
            @click="images.length ? $emit('show-images', 1) : false"
          />
        </div>
        <div v-if="images[2]" class="venue-photo venue-photo-small">
          <div
            class="venue-photo-image"
            :style="{
              backgroundImage: images[2]
                ? `url(${optimizeImage(
                    `${images[2].image_url}?tr=w-422,h-240`
                  )})`
                : 'url(/img/common/placeholder-image.png)'
            }"
            @click="images.length ? $emit('show-images', 2) : false"
          ></div>
        </div>
      </div>
    </div>
    <SocialSharing
      v-if="showSharingModal && showSharingButton"
      v-scroll-lock="showSharingModal"
      :data="space || venue"
      @close="showSharingModal = false"
    />
  </div>
</template>

<script lang="ts">
import {
  computed,
  defineComponent,
  onMounted,
  ref,
  SetupContext
} from '@vue/composition-api';
import SocialSharing from '@/Space/components/SocialSharing.vue';
import {
  useAddFavoriteSpaceMutation,
  useRemoveFavoriteSpaceMutation,
  UserRoleState,
  Space
} from '@/generated-types/graphql.types';
import { optimizeImage } from '@/util/globalHelpers';
import {
  PRE_SAVE_ACTION_TYPES,
  preSaveAction,
  resetPreSaveAction
} from '@/util/preSaveActions';
import { getItemLocalStorage, saveCurrentPath } from '@/util/utils';
import {
  useUserDetailsCompleted,
  UseUserDetailsCompletedType
} from '@/shared/composables/useUserDetailsCompleted';
import { ImageUrl } from '@/components/component.types';
import { useToast } from 'vue-toastification/composition';

export default defineComponent({
  components: {
    SocialSharing
  },
  props: {
    isSpace: {
      type: Boolean,
      default: false
    },
    images: {
      type: Array as () => ImageUrl[],
      default: () => []
    },
    space: {
      type: Object as () => Space,
      default: () => null
    },
    venue: {
      type: Object,
      default: () => null
    },
    showSharingButton: {
      type: Boolean,
      default: true
    }
  },
  setup(props: any, context: SetupContext) {
    const { root } = context;

    const user = computed<any>(() => globalThis.$store.getters['$_app/user']);
    const toast = useToast();
    const isSpaceFavorite = ref<boolean>(props.space?.is_favorite || false);
    const { performAccountFlowAction }: UseUserDetailsCompletedType =
      useUserDetailsCompleted(root);

    const { mutate: addFavoriteSpace } = useAddFavoriteSpaceMutation({});
    const { mutate: removeFavoriteSpace } = useRemoveFavoriteSpaceMutation({});

    const handleClickOnFavorite = () => {
      if (performAccountFlowAction.value && !user.value) {
        preSaveAction({
          type: PRE_SAVE_ACTION_TYPES.SPACE_ID,
          spaceId: props.space.space_id
        });

        saveCurrentPath(root.$route.fullPath.slice(1));
        performAccountFlowAction.value(UserRoleState.Booker);
        return;
      }
      makeAction();
    };

    const makeAction = (preSaved?: boolean): void => {
      if (preSaved && props.space?.is_favorite) return;
      const spaceId = props.space.space_id;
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

    onMounted(() => {
      const preSavedType = localStorage.getItem('preSavedType');
      let preSavedSpaceId = getItemLocalStorage('preSavedSpaceId');
      if (
        props.space &&
        preSavedSpaceId === props.space.space_id &&
        preSavedType &&
        preSavedType === PRE_SAVE_ACTION_TYPES.SPACE_ID
      ) {
        makeAction(true);
        resetPreSaveAction();
      }
    });

    return {
      isSpaceFavorite,
      showSharingModal: ref<boolean>(false),
      handleClickOnFavorite,
      makeAction,
      optimizeImage
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.section-hero {
  position: relative;
  @include mixins.flex-stretch;
  margin: 50px 0 30px;
  width: 100%;

  @media #{var.$large} {
    margin: 40px 0 20px;
  }

  @media #{var.$medium} {
    margin: 25px 0 13px;
    padding: 0 8px;
  }

  @media #{var.$small} {
    margin: 0;
    padding: 0;
  }

  .venue-photos-row {
    @include mixins.flex-stretch;
    margin: 0;
    border: none;
    padding: 0;
    width: 100%;
    z-index: 1;

    .venue-photos-col {
      @include mixins.flex-column-stretch;
      margin: 0;
      border: none;
      padding: 0 5px;
      width: 100%;

      .space-carousel {
        height: 300px;
        margin-bottom: 15px;

        @media #{var.$medium} {
          height: 400px;
        }
        ::v-deep {
          .vueperslides {
            width: 100%;
            height: 100%;
            &__inner {
              height: 100%;
            }
            &__parallax-wrapper {
              height: 100%;
              padding-bottom: 0 !important;
            }
          }
        }
      }

      &-1 {
        flex: 1 1 auto;
        padding-left: 0;

        @media #{var.$medium} {
          padding-right: 0;
        }

        @media #{var.$small} {
          padding-right: 0;
        }
      }

      &-2 {
        flex: 2 2 auto;
        padding-right: 0;

        @media #{var.$small}, #{var.$medium} {
          display: none;
        }
      }

      .venue-photo {
        position: relative;
        @include mixins.flex-stretch;
        margin: 0 0 30px;
        border: none;
        width: 100%;

        @media #{var.$x-large} {
          margin: 0 0 20px;
        }

        @media #{var.$large} {
          margin: 0 0 20px;
        }

        @media #{var.$medium} {
          margin: 0 0 16px;
        }

        @media #{var.$small} {
          margin: 0 0 20px;
          padding: 0;
        }

        &-image {
          position: relative;
          margin: 0;
          border: none;
          padding: 0;
          width: 100%;
          height: 100%;
          background-size: cover;
          background-repeat: no-repeat;
          background-position: center center;
          cursor: pointer;
        }

        &-large {
          height: 500px;

          @media #{var.$large} {
            height: 377px;
          }

          @media #{var.$medium} {
            height: 292px;
          }

          @media #{var.$small} {
            height: 222px;
          }
        }

        &-small {
          height: 240px;

          @media #{var.$large} {
            height: 178px;
          }

          @media #{var.$medium} {
            height: 138px;
          }
        }
      }
    }
  }

  &__btn {
    position: absolute;
    bottom: 16px;
    left: 16px;
    display: flex;

    @media #{var.$large} {
      bottom: 20px;
      left: 20px;
    }
  }
  &__btn-button.selected::v-deep {
    i {
      color: var.$red-1;
    }
  }
  &__btn-button::v-deep {
    margin-right: 20px;
    width: max-content !important;
    height: 36px;
    z-index: 2;
    //top: -120px;
    left: 30px;
    margin-bottom: 10px;

    @include mixins.font-14px-20lh-Medium;

    img {
      margin-right: 7px;
    }

    @media #{var.$small} {
      padding: 0 10px;
      margin-right: 10px;
      span {
        display: none;
      }
    }
    i {
      @media #{var.$small} {
        margin-left: 5px;
      }
    }
  }

  &__btn-view-photos {
    position: absolute !important;
    right: 16px;
    bottom: 16px;
    margin: 0;
    width: max-content !important;
    height: 36px;
    z-index: 2;

    @include mixins.font-14px-20lh-Medium;

    @media #{var.$large} {
      bottom: 20px;
      right: 20px;
    }
  }

  &__btn-view-photos--mobile {
    margin: 0;
    width: max-content;
    height: 36px;
    z-index: 2;

    display: none;

    @media #{var.$small} {
      display: initial;
    }
  }

  &__btn-button,
  &__btn-view-photos {
    border: var.$border-1-dark-4;
    background: var.$white;
    color: var.$dark-1;
    box-shadow: var.$shadow-dark-1;

    @include mixins.font-14px-20lh-Medium;
  }
}
</style>
