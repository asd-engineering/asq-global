<template>
  <main class="page">
    <section v-if="heroBlock" class="vendor-home-header">
      <div
        class="vendor-home-header__register"
        :style="{
          backgroundImage:
            'url(' +
            applyCMSImageFilters(
              heroBlock.hero_image.filename,
              $mq.phone ? 0 : 1280,
              $mq.phone ? 400 : 0,
              false
            ) +
            ')'
        }"
      >
        <h1>
          {{ $t('home.vendor.heading.title') }}
        </h1>
        <p>
          {{ $t('home.vendor.heading.description') }}
        </p>
        <Access :authorized="false">
          <router-link
            :to="{
              query: {
                authPopup: AuthPopups.SIGN_UP,
                source: SignUpSources.BECOME_VENDOR_PAGE
              }
            }"
          >
            <WMButton
              icon-class-name="fa-solid fa-building fa-lg"
              :straight="$mq && $mq.phone"
            >
              <span style="margin-left: 5px">{{
                $t('home.vendor.heading.actions.register')
              }}</span>
            </WMButton>
          </router-link>
        </Access>
      </div>
      <div class="vendor-home-header__description">
        <h2>
          {{ $t('home.vendor.heading.introduction') }}
        </h2>
        <img
          :src="
            applyCMSImageFilters(
              heroBlock.secondary_image.filename,
              $mq.phone ? 395 : 640
            )
          "
          loading="lazy"
          :alt="heroBlock.secondary_image.alt"
          :title="heroBlock.secondary_image.title"
        />
      </div>
    </section>
    <section class="vendor-home-features">
      <div class="vendor-home__feature">
        <i class="fa-solid fa-calendar-days fa-lg" />
        <h3>{{ $t('home.vendor.features.booking.title') }}</h3>
        <p>
          {{ $t('home.vendor.features.booking.description') }}
        </p>
      </div>
      <div class="vendor-home__feature">
        <i class="fa-solid fa-comments fa-lg" />
        <h3>{{ $t('home.vendor.features.chat.title') }}</h3>
        <p>
          {{ $t('home.vendor.features.chat.description') }}
        </p>
      </div>
      <div class="vendor-home__feature">
        <i class="fa-solid fa-money-bill-transfer fa-lg"></i>
        <h3>{{ $t('home.vendor.features.finance.title') }}</h3>
        <p>
          {{ $t('home.vendor.features.finance.description') }}
        </p>
      </div>
    </section>
    <section class="vendor-home-space">
      <img src="/img/vendor/venue_space.png" alt="Space image" loading="lazy" />
      <div class="vendor-home-space__church"></div>
      <div class="vendor-home-space__cabin"></div>
      <div class="vendor-home-space__item">
        <h2>
          {{ $t('home.vendor.space.introduction.title') }}
        </h2>
        <p class="vendor-home-space__description">
          {{ $t('home.vendor.space.introduction.description') }}
        </p>
      </div>
      <div class="vendor-home-space__item">
        <h3>{{ $t('home.vendor.space.help.title') }}</h3>
        <p class="vendor-home-space__info">
          {{ $t('home.vendor.space.help.description') }}
        </p>
      </div>
      <div class="vendor-home-space__item">
        <h3>
          {{ $t('home.vendor.space.city.title') }}
        </h3>
        <p class="vendor-home-space__info">
          {{ $t('home.vendor.space.city.description') }}
        </p>
      </div>
      <Access :authorized="false">
        <router-link
          :to="{
            query: {
              authPopup: AuthPopups.SIGN_UP,
              source: SignUpSources.BECOME_VENDOR_PAGE
            }
          }"
        >
          <WMButton
            :straight="$mq && $mq.phone"
            icon-class-name="fa-solid fa-building fa-lg"
          >
            <span style="margin-left: 5px">{{
              $t('home.vendor.space.actions.upload')
            }}</span>
          </WMButton>
        </router-link>
      </Access>
      <Access v-if="user && !user.organisation_id">
        <router-link
          :to="useGetLocalizedPath('vendor/onboarding/organisation-details')"
        >
          <WMButton
            icon-class-name="fa-solid fa-building fa-lg"
            :straight="$mq && $mq.phone"
          >
            <span style="margin-left: 5px">{{
              $t('home.vendor.space.actions.upload')
            }}</span>
          </WMButton>
        </router-link>
      </Access>
      <div class="vendor-home-space__informal"></div>
      <div class="vendor-home-space__meeting"></div>
    </section>
    <section class="vendor-home-register">
      <div class="vendor-home-register-info">
        <div class="vendor-home-register__heading">
          <h2>
            {{ $t('home.vendor.register.heading.title') }}
          </h2>
          <p>
            {{ $t('home.vendor.register.heading.description') }}
          </p>
        </div>
        <ul class="vendor-home-register-steps">
          <li class="vendor-home-register__step">
            <span class="vendor-home-register__step-number"> 1 </span>
            <p>
              {{ $t('home.vendor.register.steps.register.title') }}
            </p>
            <span>
              {{ $t('home.vendor.register.steps.register.description') }}
            </span>
          </li>
          <li class="vendor-home-register__step">
            <span class="vendor-home-register__step-number"> 2 </span>
            <p>
              {{ $t('home.vendor.register.steps.venue.title') }}
            </p>
            <span>
              {{ $t('home.vendor.register.steps.venue.description') }}
            </span>
          </li>
          <li class="vendor-home-register__step">
            <span class="vendor-home-register__step-number"> 3 </span>
            <p>
              {{ $t('home.vendor.register.steps.spaces.title') }}
            </p>
            <span>
              {{ $t('home.vendor.register.steps.spaces.description') }}
            </span>
          </li>
        </ul>
        <Access :authorized="false">
          <router-link
            :to="{
              query: {
                authPopup: AuthPopups.SIGN_UP,
                source: SignUpSources.BECOME_VENDOR_PAGE
              }
            }"
          >
            <WMButton
              icon-class-name="fa-solid fa-building fa-lg"
              :straight="$mq && $mq.phone"
            >
              <span style="margin-left: 5px">{{
                $t('home.vendor.register.actions.join')
              }}</span>
            </WMButton>
          </router-link>
        </Access>
      </div>
      <img src="/img/vendor/space_creation.png" alt="" loading="lazy" />
    </section>
    <section class="trust">
      <TrustPublication />
    </section>
    <section class="vendor-home-questions">
      <h2>{{ $t('home.vendor.questions.heading') }}</h2>
      <ul class="vendor-home-questions-list">
        <li
          v-for="question in questions"
          :key="question"
          class="vendor-home-questions__item"
        >
          <Accordion>
            <template #header="{ collapsed }">
              <div class="vendor-home-questions__heading">
                <p>
                  {{ $t(`home.vendor.questions.list.${question}.title`) }}
                </p>
                <i
                  :class="[
                    {
                      'fa-solid fa-chevron-up fa-2xs': !collapsed,
                      'fa-solid fa-chevron-down fa-2xs': collapsed
                    }
                  ]"
                />
              </div>
            </template>
            <template #body>
              <p class="vendor-home-questions__body">
                {{ $t(`home.vendor.questions.list.${question}.description`) }}
              </p>
            </template>
          </Accordion>
        </li>
      </ul>

      <div class="vendor-home-questions-actions">
        <a href="mailto:help@asq.global">
          <WMButton
            :straight="$mq && $mq.phone"
            color="accent"
            icon-class-name="fa-solid fa-envelope fa-lg"
          >
            <span style="margin-left: 5px">{{
              $t('home.vendor.questions.actions.contact')
            }}</span>
          </WMButton>
        </a>
      </div>
    </section>
    <section class="vendor-home-footer">
      <h2>
        {{ $t('home.vendor.footer.title') }}
      </h2>
      <div class="vendor-home-footer-actions">
        <Access :authorized="false">
          <router-link
            :to="{
              query: {
                authPopup: AuthPopups.SIGN_UP,
                source: SignUpSources.BECOME_VENDOR_PAGE
              }
            }"
          >
            <WMButton icon-class-name="fa-solid fa-building fa-lg">
              <span style="margin-left: 5px">{{
                $t('home.vendor.footer.actions.upload')
              }}</span>
            </WMButton>
          </router-link>
        </Access>
        <Access v-if="user && !user.organisation_id">
          <router-link
            :to="useGetLocalizedPath('vendor/onboarding/organisation-details')"
          >
            <WMButton
              icon-class-name="fa-solid fa-building fa-lg"
              :straight="false"
            >
              <span style="margin-left: 5px">{{
                $t('home.vendor.footer.actions.upload')
              }}</span>
            </WMButton>
          </router-link>
        </Access>

        <span>
          {{ $t('home.vendor.footer.actions.free') }}
        </span>
      </div>
    </section>
  </main>
</template>

<script lang="ts">
import {
  defineComponent,
  ref,
  SetupContext,
  onMounted,
  computed,
  getCurrentInstance,
  watch
} from '@vue/composition-api';
import Accordion from '@/components/Accordion.vue';
import Access from '@/components/Access.vue';
import {
  AuthPopups,
  SignUpSources
} from '@/Authentication/authentication.const';
import TrustPublication from '@/components/TrustPublication.vue';
import { useGetLocalizedPath } from '@/util/globalHelpers';
import { useMeta } from '@/shared/composables/useMeta';
import { SITE_URL } from '@/App.vue';
import { UseQueryReturn } from '@vue/apollo-composable/dist/useQuery';
import { useStoryblokBridge } from '@/shared/composables/useStoryblokBridge';
import {
  GetHomeVendorPageContentQuery,
  GetHomeVendorPageContentQueryVariables,
  useGetHomeVendorPageContentQuery
} from '@/generated-types/graphql.types';
import { applyCMSImageFilters } from '@/StoryBlok/helpers';

export default defineComponent({
  components: {
    TrustPublication,
    Accordion,
    Access
  },
  setup(_: any, context: SetupContext) {
    const { root } = context;
    const instance = getCurrentInstance();

    const {
      result,
      refetch
    }: UseQueryReturn<
      GetHomeVendorPageContentQuery,
      GetHomeVendorPageContentQueryVariables
    > = useGetHomeVendorPageContentQuery({ enabled: true });
    const storyBase = ref<any>(null);
    const story = computed({
      get: () => storyBase.value,
      set: (value: any) => (storyBase.value = value)
    });

    const heroBlock = computed(() => {
      if (story.value?.content && story.value.content.body) {
        return story.value.content.body.find(
          el => el.component === 'Vendor hero'
        );
      }
      return null;
    });

    watch(
      () => result.value,
      () => {
        if (result.value) {
          storyBase.value = JSON.parse(
            result.value.get_home_vendor_cms_content.story
          ).story;
        }
      },
      { immediate: true }
    );

    /**
     * Watch for locale change and refetch the home page content
     */
    watch(
      () => globalThis.$i18n.locale,
      () => {
        refetch();
      }
    );

    const questions = [
      'payout',
      'monitoring',
      'offers',
      'booking_request',
      'call',
      'calendars'
    ];
    const user = computed<any>(() => globalThis.$store.getters['$_app/user']);

    if (window.location.search.includes('_storyblok')) {
      // load the bridge only inside of Storyblok Editor
      useStoryblokBridge(story);
      instance.$on('storyPublished', refetch);
    }

    onMounted(() => {
      useMeta({
        title: root.$i18n.t('meta.home_vendor.title_tag'),
        description: root.$i18n
          .t('meta.home_vendor.description_tag'),
        url: `${SITE_URL}/vendor`,
        noIndex: false
      });
    });

    return {
      heroBlock,
      questions,
      user,
      AuthPopups,
      SignUpSources,
      applyCMSImageFilters,
      useGetLocalizedPath
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/mixins';
@use 'src/shared/scss/base/var';

.vendor-home {
  &-header {
    &__register {
      position: relative;
      box-sizing: border-box;
      width: 100%;
      //background-image: url('https://media.asq.global/gallery/assets/home/section_search_Jf5W87J-7dB.jpg');
      background-position: center;
      background-repeat: no-repeat;
      background-size: cover;
      height: 550px;
      padding: 60px;
      box-shadow: var.$shadow-dark-4;
      @media #{var.$medium-l} {
        height: 450px;
      }
      @media #{var.$medium} {
        height: 400px;
        padding: 45px;
      }
      @media #{var.$small} {
        padding: 44px 20px 0 20px;
        height: 400px;
        width: calc(100% + 32px);
        margin: -16px;
        button {
          display: none;
        }
      }

      &::before {
        left: 0;
        top: 0;
        content: '';
        width: 100%;
        height: 100%;
        position: absolute;
        background: linear-gradient(
          360deg,
          rgba(0, 0, 0, 0.35) 0%,
          rgba(0, 0, 0, 0.35) 100%
        );
      }
      & > * {
        z-index: 2;
        position: relative;
      }
      h1 {
        color: var.$white;
        font-size: 56px;
        margin-bottom: 30px;
        margin-top: 60px;
        line-height: 60px;
        @media #{var.$medium} {
          margin-top: 30px;
        }
        @media #{var.$small} {
          margin-top: 0;
          font-size: 36px;
          line-height: 40px;
          text-align: center;
        }
      }
      p {
        @include mixins.font-20px-26lh-Regular;
        color: var.$white;
        max-width: 600px;
        margin-bottom: 60px;
        @media #{var.$medium} {
          margin-bottom: 30px;
        }
        @media #{var.$small} {
          @include mixins.font-18px-24lh-Regular;
          text-align: center;
          max-width: 100%;
        }
      }
    }
    &__description {
      margin-top: 60px;
      position: relative;
      display: flex;
      align-items: flex-end;
      justify-content: space-between;
      width: 100%;
      @media #{var.$small} {
        flex-direction: column-reverse;
        margin-top: -80px;
      }
      @media #{var.$small-m} {
        margin-top: -130px;
      }
      img {
        width: 50%;
        position: absolute;
        right: 0;
        @media #{var.$small} {
          position: relative;
          width: 100%;
        }
      }
      h2 {
        box-sizing: border-box;
        font-size: 26px;
        line-height: 38px;
        font-weight: bold;
        max-width: 500px;
        @media #{var.$medium} {
          width: 50%;
          padding-right: 20px;
        }
        @media #{var.$small} {
          width: 100%;
          max-width: 100%;
          margin-top: 40px;
          @include mixins.font-20px-24lh-Bold;
          text-align: center;
        }
      }
    }
  }
  &-features {
    display: flex;
    align-items: center;
    justify-content: space-around;
    margin-top: 90px;
    @media #{var.$small} {
      margin-top: 0;
      flex-direction: column;
    }
  }
  &__feature {
    text-align: center;
    box-sizing: border-box;
    padding: 0 20px;
    @media #{var.$small} {
      padding: 0;
      margin-top: 40px;
    }
    i {
      width: 56px;
      height: 56px;
      font-size: 26px;
      line-height: 56px;
      border-radius: 50%;
      color: var.$white;
      display: inline-block;
      text-align: center;
      min-width: 56px;
      background-color: var.$blue-1;
      box-shadow: var.$shadow-blue-2;
    }
    h3 {
      @include mixins.font-20px-24lh-Bold;
      margin-top: 25px;
    }
    p {
      @include mixins.font-16px-22lh-Regular;
      color: var.$dark-6;
      margin-top: 10px;
    }
  }
  &-space {
    position: relative;
    text-align: center;
    margin: 0 -44px;
    overflow: hidden;
    margin-top: 100px;
    padding-bottom: 75px;
    @media #{var.$medium} {
      margin: 40px 0 0 0;
    }
    @media #{var.$small} {
      margin: 0;
      padding: 48px 0;
    }
    &__church,
    &__informal,
    &__meeting,
    &__cabin {
      @media #{var.$medium} {
        display: none;
      }
      @media #{var.$small} {
        display: none;
      }
    }
    &__church {
      background-image: url('/img/vendor/venue_church.png');
      position: absolute;
      top: -30px;
      right: 0;
      height: 400px;
      width: 296px;
      @media #{var.$medium-l} {
        right: -50px;
      }
    }
    &__cabin {
      background-image: url('/img/vendor/venue_cabin.png');
      position: absolute;
      top: 39px;
      left: 0;
      height: 308px;
      width: 233px;
      @media #{var.$medium-l} {
        left: -50px;
      }
    }
    &__informal {
      background-image: url('/img/vendor/venue_informal.png');
      position: absolute;
      bottom: 200px;
      left: 0;
      height: 310px;
      width: 326px;
      @media #{var.$medium-l} {
        left: -90px;
      }
    }
    &__meeting {
      background-image: url('/img/vendor/venue_meeting.png');
      position: absolute;
      bottom: 200px;
      right: 0;
      height: 249px;
      width: 333px;
      @media #{var.$medium-l} {
        right: -90px;
      }
    }
    img {
      margin-bottom: 30px;
      @media #{var.$small} {
        width: 100%;
        margin-bottom: 0;
      }
    }
    &__item {
      max-width: 700px;
      margin-top: 35px;
      margin-left: auto;
      margin-right: auto;
      h2 {
        @include mixins.font-28px-38lh-Black;
      }
      h3 {
        @include mixins.font-20px-24lh-Bold;
      }
      @media #{var.$small} {
        margin-top: 40px;
        h2 {
          @include mixins.font-20px-24lh-Bold;
        }
      }
    }
    &__info {
      color: var.$dark-6;
      @include mixins.font-16px-22lh-Regular;
      margin-top: 15px;
      max-width: 350px;
      margin-left: auto;
      margin-right: auto;
      @media #{var.$small} {
        color: var.$dark-1;
      }
    }
    &__description {
      @include mixins.font-20px-26lh-Regular;
      margin-top: 10px;
      @media #{var.$small} {
        margin-top: 15px;
        @include mixins.font-16px-22lh-Regular;
      }
    }
    &::v-deep button {
      margin: 60px auto;
      /**TODO */
      padding: 17px 48px;
      @media #{var.$small} {
        margin: 40px 0 0;
      }
    }
  }
  &-register {
    box-sizing: border-box;
    margin: 0 -44px 30px -44px;
    padding: 40px 0 60px 44px;
    background: linear-gradient(102.96deg, #f6f6f5 1.86%, #f8f8f8 99.39%);
    display: flex;
    align-items: flex-end;
    justify-content: space-between;
    @media #{var.$medium} {
      flex-direction: column-reverse;
      padding: 40px;
      align-items: center;
      margin: 0 -16px;
    }
    @media #{var.$small} {
      padding: 0;
      margin: 0 -16px;
      flex-direction: column-reverse;
    }
    img {
      @media #{var.$small} {
        width: 100%;
        padding: 24px 16px;
        box-sizing: border-box;
      }
    }
    &-info {
      padding-right: 20px;
      @media #{var.$medium} {
        padding-top: 30px;
        padding-right: 0;
        & > * {
          margin-left: auto;
          margin-right: auto;
        }
      }
      @media #{var.$small} {
        padding: 0 16px 40px;
      }
    }
    &__heading {
      h2 {
        @include mixins.font-28px-38lh-Black;
        @media #{var.$medium} {
          text-align: center;
        }
        @media #{var.$small} {
          @include mixins.font-20px-24lh-Bold;
        }
      }
      p {
        @include mixins.font-18px-24lh-Regular;
        @media #{var.$medium} {
          text-align: center;
        }
      }
    }
    &-steps {
      margin-top: 65px;
      display: flex;
      margin-bottom: 80px;
      @media #{var.$medium} {
        margin-bottom: 30px;
        align-items: center;
        justify-content: center;
      }
      @media #{var.$small} {
        margin-top: 0;
        margin-bottom: 28px;
        flex-direction: column;
      }
    }
    &__step {
      list-style: none;
      align-items: flex-start;
      justify-content: space-around;
      margin-right: 20px;
      @media #{var.$medium} {
        justify-content: space-between;
      }
      @media #{var.$small} {
        margin-top: 24px;
        margin-right: 0;
      }
      span {
        @include mixins.font-14px-20lh-Regular;
        color: var.$dark-6;
      }
      & > &-number {
        display: inline-block;
        text-align: center;
        color: var.$white;
        background-color: var.$dark-1;
        border-radius: 50%;
        width: 18px;
        height: 18px;
        line-height: 18px;
        @include mixins.font-12px-18lh-Medium;
      }
      p {
        @include mixins.font-16px-22lh-Regular;
        font-weight: 500;
        margin-top: 10px;
      }
    }
  }
  &-questions {
    padding: 60px;
    @media #{var.$medium} {
      padding: 40px 0;
    }
    @media #{var.$small} {
      padding: 35px 0;
    }
    h2 {
      text-align: center;
      @include mixins.font-28px-38lh-Black;
    }
    &-list {
      display: flex;
      flex-wrap: wrap;
      margin-top: 40px;
    }
    &__item {
      box-sizing: border-box;
      padding: 0 20px;
      flex: 50%;
      list-style: none;
      @media #{var.$small} {
        flex: 100%;
        padding: 0;
      }
    }
    &__heading {
      width: 100%;
      display: flex;
      align-items: center;
      justify-content: space-between;
      p {
        padding: 5px 16px;
        @include mixins.font-18px-24lh-Regular;
      }
    }
    &__body {
      @include mixins.font-16px-22lh-Regular;
      color: var.$dark-6;
      padding: 18px 16px;
    }
    &-actions {
      display: flex;
      align-items: center;
      justify-content: center;
      margin-top: 40px;
      @media #{var.$small} {
        margin-top: 10px;
        flex-direction: column;
      }
      & > * {
        margin: 0 13px;
        @media #{var.$small} {
          margin-top: 20px;
        }
      }
    }
  }
  &-footer {
    position: relative;
    box-sizing: border-box;
    width: 100%;
    height: 316px;
    background-image: url('/img/vendor/venue_footer.jpg');
    background-size: cover;
    padding: 50px 60px;
    box-shadow: var.$shadow-dark-4;
    &::before {
      left: 0;
      top: 0;
      content: '';
      width: 100%;
      height: 100%;
      position: absolute;
      background: linear-gradient(
        360deg,
        rgba(0, 0, 0, 0.35) 0%,
        rgba(0, 0, 0, 0.35) 100%
      );
    }
    @media #{var.$small} {
      margin: 0 -16px;
      margin-bottom: -16px;
      padding: 40px 16px;
      width: calc(100% + 32px);
    }
    & > * {
      z-index: 2;
      position: relative;
    }
    h2 {
      font-size: 56px;
      line-height: 60px;
      color: var.$white;
      max-width: 660px;
      @media #{var.$small} {
        font-size: 32px;
        line-height: 40px;
        max-width: 100%;
      }
    }
    &-actions {
      margin-top: 30px;
      display: flex;
      align-items: center;
      span {
        @include mixins.font-18px-24lh-Regular;
        color: var.$white;
        font-weight: 500;
      }
      button {
        margin-right: 25px;
      }
    }
  }
}
</style>
