<template>
  <div v-if="allFeedbacks.length" class="testimonials-block">
    <h2 class="testimonials-block__title">
      {{ $t('home.testimonials.testimonials_title') }}
    </h2>
    <div class="testimonials-block__toggle">
      <Toggle v-model="toggleViewMode" class="testimonials-block__toggle-view">
        <Option
          v-if="bookerFeedbacks && bookerFeedbacks.length"
          :value="TestimonialView.BOOKER"
          :label="
            $t('home.testimonials.toggle_option_names.bookers')
          "
          :class="toggleViewMode === TestimonialView.BOOKER ? 'active' : ''"
          @click="switchToggleViewMode"
        />
        <Option
          v-if="vendorFeedbacks && vendorFeedbacks.length"
          :value="TestimonialView.VENDOR"
          :label="
            $t('home.testimonials.toggle_option_names.vendors')
          "
          :class="toggleViewMode === TestimonialView.VENDOR ? 'active' : ''"
          @click="switchToggleViewMode"
        />
      </Toggle>
    </div>
    <div class="testimonials-block__content">
      <vueper-slides
        :slide-ratio="1 / 4"
        :touchable="false"
        :arrows="true"
        :fade="true"
        :lazy="true"
        class="no-shadow"
        bullets-outside
        :breakpoints="slidesBreakpoints"
        @slide="onSlideChange"
      >
        <template #arrow-left>
          <i class="fa-solid fa-chevron-left fa-lg" />
        </template>

        <template #arrow-right>
          <i class="fa-solid fa-chevron-right fa-lg" />
        </template>
        <vueper-slide
          v-for="(feedback, i) in scopedFeedbacks"
          :key="i"
          style="background-color: #fff"
        >
          <template #content>
            <div class="vueperslide__content-wrapper">
              <img
                v-if="feedback.avatar_url"
                :src="`${feedback.avatar_url}?tr=w-100,h-100,fo-face`"
                alt="User Avatar"
                class="feedback-avatar"
                width="100"
                height="100"
                loading="lazy"
              />
              <div v-else class="feedback-avatar-dummy">
                <i class="fa-solid fa-comment-dots fa-2xl" />
              </div>
              <p class="feedback-title">{{ feedback.user_name }}</p>
              <p
                v-if="
                  feedback.user_company_name && feedback.user_company_position
                "
                class="feedback-occupation"
              >
                {{ feedback.user_company_position }},
                {{ feedback.user_company_name }}
              </p>
              <div class="feedback-text__wrapper">
                <p
                  v-for="(chunk, index) in chunkText(feedback.feedback)"
                  :class="[
                    'feedback-text__text',
                    {
                      'animate-first': sliderVisible && index === 0,
                      'animate-middle':
                        sliderVisible &&
                        index !== 0 &&
                        index !== chunkText(feedback.feedback).length - 1,
                      'animate-last':
                        sliderVisible &&
                        index === chunkText(feedback.feedback).length - 1
                    }
                  ]"
                  :key="`slide-${index}-${animationKey}`"
                  :style="
                    sliderVisible && {
                      width: chunk.length + 'ch',
                      opacity: index === 0 ? 1 : 0,
                      'animation-delay': index > 0 ? index * 2 + 's' : '0s'
                    }
                  "
                >
                  {{ chunk }}
                </p>
              </div>
              <div
                v-observe-visibility="{
                  callback: sliderVisibilityChanged,
                  once: true
                }"
              ></div>
            </div>
          </template>
        </vueper-slide>
      </vueper-slides>
    </div>
  </div>
</template>

<script lang="ts">
import {
  watch,
  computed,
  defineComponent,
  ref,
  SetupContext
} from '@vue/composition-api';
import Toggle, { Option } from '@/uikit/Toggle.vue';
import { TestimonialView } from '@/Home/home.const';
import {
  Feedback,
  useGetAllFeedbacksQuery,
  UserRoleState,
  GetAllFeedbacksQuery,
  GetAllFeedbacksQueryVariables
} from '@/generated-types/graphql.types';
import { UseQueryReturn } from '@vue/apollo-composable/dist/useQuery';
import { ApolloQueryResult } from 'apollo-client/core/types';

export default defineComponent({
  name: 'Testimonials',
  components: {
    Option,
    Toggle
  },
  setup(_: unknown, context: SetupContext) {
    const { root } = context;
    const allFeedbacks = ref<Feedback[]>([]);

    const {
      onResult
    }: UseQueryReturn<GetAllFeedbacksQuery, GetAllFeedbacksQueryVariables> =
      useGetAllFeedbacksQuery();

    onResult((result: ApolloQueryResult<GetAllFeedbacksQuery>) => {
      allFeedbacks.value = result?.data?.get_all_feedbacks || [];
    });

    const toggleViewMode = ref<TestimonialView>(TestimonialView.BOOKER);
    const bookerFeedbacks = computed(() => {
      return allFeedbacks.value.filter(
        feedback => feedback.user_role === UserRoleState.Booker
      );
    });
    const vendorFeedbacks = computed<Feedback[]>(() => {
      return allFeedbacks.value
        .filter(feedback => feedback.user_role === UserRoleState.Vendor)
        .filter(Boolean);
    });

    /**
     * Watch booker feedbacks. If none, switch view mode to vendors.
     */
    watch(
      () => bookerFeedbacks.value,
      () => {
        if (!bookerFeedbacks.value.length) {
          toggleViewMode.value = TestimonialView.VENDOR;
        }
      },
      { immediate: true }
    );

    /**
     * Watch vendor feedbacks. If none, switch view mode to bookers.
     */
    watch(
      () => vendorFeedbacks.value,
      () => {
        if (!vendorFeedbacks.value.length) {
          toggleViewMode.value = TestimonialView.BOOKER;
        }
      },
      { immediate: true }
    );

    const switchToggleViewMode = (): void => {
      toggleViewMode.value =
        toggleViewMode.value === TestimonialView.BOOKER
          ? TestimonialView.VENDOR
          : TestimonialView.BOOKER;
      onSlideChange();
    };

    const slidesBreakpoints: {
      [key: number]: { fixedHeight: string; touchable?: boolean };
    } = {
      1200: {
        fixedHeight: '400px'
      },
      960: {
        fixedHeight: '500px',
        touchable: true
      },
      375: {
        fixedHeight: '500px',
        touchable: true
      }
    };

    const sliderVisible = ref<boolean>(false);

    /**
     * Callback from the v-observe-visibility directive.
     * @param isVisible
     * @param _
     */
    const sliderVisibilityChanged = (isVisible: boolean, _: any) => {
      sliderVisible.value = isVisible;
    };

    const chunkSize = ref<number>(100);

    watch(
      () => root.$mq,
      () => {
        if (root.$mq.phone) {
          chunkSize.value = 30;
        } else if (root.$mq.tablet) {
          chunkSize.value = 50;
        } else {
          chunkSize.value = 100;
        }
      },
      { immediate: true, deep: true }
    );

    /**
     * Split feedback text into chunks of a given size.
     * @param text
     */
    const chunkText = (text: string): string => {
      const result = [];
      const words = text.split(' ');
      let currentChunk = '';

      words.forEach((word: string) => {
        if (currentChunk.length + word.length > chunkSize.value) {
          result.push(currentChunk);
          currentChunk = word;
        } else {
          currentChunk += (currentChunk.length > 0 ? ' ' : '') + word;
        }
      });

      if (currentChunk.length > 0) {
        result.push(currentChunk);
      }

      return result;
    };

    const animationKey = ref<number>(0);

    /**
     * Callback from the vueper-slides component that updates the animation key to restart the animation.
     */
    const onSlideChange = () => {
      animationKey.value += 1;
    };

    return {
      allFeedbacks,
      animationKey,
      bookerFeedbacks,
      chunkSize,
      scopedFeedbacks: computed(() => {
        return toggleViewMode.value === TestimonialView.BOOKER
          ? bookerFeedbacks.value
          : vendorFeedbacks.value;
      }),
      sliderVisible,
      slidesBreakpoints,
      toggleViewMode,
      vendorFeedbacks,
      TestimonialView,
      chunkText,
      onSlideChange,
      sliderVisibilityChanged,
      switchToggleViewMode
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

@keyframes typeStart {
  0% {
    width: 0;
  }
  99.9% {
    border-right: 0.15em solid var.$blue-2;
  }
  100% {
    border: none;
  }
}

@-webkit-keyframes typeStart {
  0% {
    width: 0;
  }
  99.9% {
    border-right: 0.15em solid var.$blue-2;
  }
  100% {
    border: none;
  }
}

@keyframes typeMiddle {
  0% {
    width: 0;
  }
  1% {
    opacity: 1;
  }
  99.9% {
    border-right: 0.15em solid var.$blue-2;
  }
  100% {
    opacity: 1;
    border: none;
  }
}

@-webkit-keyframes typeMiddle {
  0% {
    width: 0;
  }
  1% {
    opacity: 1;
  }
  99.9% {
    border-right: 0.15em solid var.$blue-2;
  }
  100% {
    opacity: 1;
    border: none;
  }
}

@keyframes typeLast {
  0% {
    width: 0;
  }
  1% {
    opacity: 1;
  }
  100% {
    opacity: 1;
  }
}

@-webkit-keyframes typeLast {
  0% {
    width: 0;
  }
  1% {
    opacity: 1;
  }
  100% {
    opacity: 1;
  }
}

@keyframes blink {
  50% {
    border-color: transparent;
  }
}

@-webkit-keyframes blink {
  50% {
    border-color: transparent;
  }
}

.testimonials-block {
  margin: 40px 0 80px;
  box-shadow: var.$shadow-blue-2;
  border-radius: 10px;

  &__content {
    margin: 0 40px 0 40px;

    .fa-solid {
      color: var.$dark-1;
    }
    @media (max-width: 540px) {
      .fa-chevron-left {
        position: absolute;
        left: -30px;
      }
      .fa-chevron-right {
        position: absolute;
        right: -30px;
      }
    }

    ::v-deep .vueperslides__bullet .default {
      background-color: var.$dark-4;
      border: none;
      box-shadow: none;
      transition: 0.3s;
      width: 16px;
      height: 16px;
    }

    ::v-deep .vueperslides__bullet--active .default {
      background-color: var.$blue-1;
    }

    .feedback-avatar {
      border-radius: 50%;
      width: 100px;

      &-dummy {
        background-color: var.$blue-2;
        border-radius: 50%;
        height: 90px;
        width: 90px;
        display: flex;
        align-items: center;
        align-content: center;
        justify-content: center;

        .fa-solid {
          color: var.$white;
        }
      }
    }

    .feedback-title {
      margin: 20px 0;
      @include mixins.font-16px-22lh-Bold;
    }

    .feedback-occupation {
      margin: 0 0 20px;
    }

    .feedback-text {
      &__wrapper {
        display: flex;
        flex-direction: column;
        width: 100%;
        align-items: center;
      }

      &__text {
        width: 100%;
        white-space: nowrap;
        overflow: hidden;
        font-family: monospace;
        font-size: 14px;
        border-right: 0.15em solid var.$blue-2;

        &.animate-first {
          -webkit-animation: typeStart 2s steps(40, end);
          animation: typeStart 2s steps(40, end);
          -webkit-animation-fill-mode: forwards;
          animation-fill-mode: forwards;
        }

        &.animate-middle {
          -webkit-animation: typeMiddle 2s steps(40, end);
          animation: typeMiddle 2s steps(40, end);
          -webkit-animation-fill-mode: forwards;
          animation-fill-mode: forwards;
        }

        &.animate-last {
          -webkit-animation: typeLast 2s steps(40, end),
            blink 0.5s step-end infinite alternate;
          animation: typeLast 2s steps(40, end),
            blink 0.5s step-end infinite alternate;
          -webkit-animation-fill-mode: forwards;
          animation-fill-mode: forwards;
        }
      }
    }
  }

  &__toggle {
    margin: 20px auto 0 auto;
    width: 20vw;

    @media #{var.$small} {
      width: 200px;
    }

    &-view {
      background-color: var.$blue-3;
      min-width: 200px;

      .ui-toggle-option {
        color: var.$white;
        padding: 5px 0;
      }
      .active {
        color: var.$dark-1;
      }

      ::v-deep.ui-toggle--active {
        border: var.$border-1-blue-3 !important;
      }
    }
  }

  &__title {
    text-align: center;
    margin-top: 40px;
    @include mixins.font-28px-38lh-Black;
  }
  &__list {
    margin-top: 30px;
    display: flex;
    flex-wrap: wrap;
    justify-content: center;
  }
}
</style>
