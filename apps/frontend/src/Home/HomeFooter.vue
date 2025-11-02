<template>
  <div class="section section-footer">
    <div class="section-footer-row">
      <div class="section-footer-col">
        <h2 class="section-footer-title">
          {{ $t('home.footer.label_title') }}
        </h2>
        <h3 class="section-footer-subtitle">
          {{ $t('home.footer.label_subtitle') }}
        </h3>

        <div class="section-footer-items">
          <div
            v-for="item in locations"
            :key="item.name"
            class="section-footer-item"
          >
            <span class="section-footer-item-title">
              {{ $t(`home.footer.items.${item.name}.label_title`) }}
            </span>
            <div class="section-footer-item-image">
              <img
                :src="`https://media.asq.global/gallery/assets/common/${item.icon}.png?tr=h-1,w-1:${item.resize}`"
                :data-src="`https://media.asq.global/gallery/assets/common/${item.icon}.png${item.resize}`"
                v-observe-visibility="{
                  callback: visibilityChanged,
                  once: true
                }"
                alt="Footer icon"
                loading="lazy"
              />
            </div>
          </div>
        </div>

        <h3 class="section-footer-text">
          {{ $t('home.footer.text') }}
        </h3>

        <div class="section-footer-actions">
          <WMButton
            data-gtm="home_page_scroll_to_search_button"
            class="section-footer-action-button"
            icon-class-name="fa-solid fa-magnifying-glass fa-sm"
            @click="intentToSearch"
          >
            {{ $t('common.search') }}
          </WMButton>
        </div>
      </div>
      <div
        v-if="!$mq.phone"
        class="section-footer-col section-footer-footer-image"
      >
        <div class="section-footer-col-bg">
          <img
            class="section-footer-col-bg__image"
            data-src="https://media.asq.global/gallery/assets/home/footer-find-bg_S_q7tdyhx.png?tr=w-500"
            src="https://media.asq.global/gallery/assets/home/footer-find-bg_S_q7tdyhx.png?tr=h-1,w-1:w-500"
            alt="Footer background"
            title="Footer background"
            v-observe-visibility="{
              callback: visibilityChanged,
              once: true
            }"
            loading="lazy"
            width="500"
            height="500"
          />
        </div>
      </div>
    </div>
  </div>
</template>

<script lang="ts">
import { defineComponent, SetupContext } from '@vue/composition-api';
import { LOCATIONS } from '@/shared/const';
import { visibilityChanged } from '@/util/globalHelpers';

export default defineComponent({
  setup(_: any, context: SetupContext) {
    const { root } = context;

    const intentToSearch = (): void => {
      const searchInput = document.querySelector(
        'input[type="search"]'
      ) as HTMLInputElement;

      root.$scrollTo('#hero_search', 1500, { offset: -100 });

      if (searchInput) {
        searchInput.focus();
        searchInput.select();
      }
    };

    return {
      locations: LOCATIONS,
      intentToSearch,
      visibilityChanged
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.section-footer {
  @include mixins.flex-column-stretch-start;
  margin: 0 0 40px;
  border: none;
  padding: 0;

  &,
  & * {
    box-sizing: border-box;
  }

  .section-footer-row {
    @include mixins.flex-stretch;
    margin: 0;
    border: none;
    padding: 0;

    .section-footer-col {
      @include mixins.flex-column-stretch-center;
      @include mixins.flex-1;
      margin: 0;
      border: none;
      padding: 16px;
      width: 50%;

      @media #{var.$small} {
        align-items: center;
        text-align: center;
      }

      &:first-child {
        padding: 16px 16px 16px 0;

        @media #{var.$medium} {
          padding-right: 10px;
        }

        @media #{var.$small} {
          padding-right: 0;
        }
      }

      &:last-child {
        padding: 16px 0 16px 16px;

        @media #{var.$medium} {
          padding-left: 0;
        }

        @media #{var.$small} {
          padding-left: 0;
        }
      }

      .section-footer-col-bg {
        width: 100%;
        height: 100%;
        box-shadow: var.$shadow-dark-5;

        &__image {
          width: 100%;
          height: 100%;
          object-fit: cover;
        }
      }
    }

    .section-footer-title {
      @include mixins.font-28px-38lh-Black;
      margin: 0 0 12px;
      color: var.$dark-1;

      @media #{var.$small} {
        @include mixins.font-20px-24lh-Bold;
      }
    }

    .section-footer-subtitle {
      @include mixins.font-18px-24lh-Regular;
      margin: 0 0 28px;
      color: var.$home-subtitle;
    }

    .section-footer-items {
      @include mixins.flex-center-between;
      margin: 0 0 28px;
      border-bottom: var.$border-1-dark-1;
      flex-wrap: wrap;

      @media #{var.$medium}, #{var.$small} {
        flex-wrap: wrap;
      }

      .section-footer-item {
        @include mixins.flex-column-center;
        margin: 10px 0;
        padding: 0 50px 0 0;
        height: 120px;
        width: 25%;

        &-title {
          @include mixins.font-16px-22lh-Medium;
          margin: 0 0 5px;
          color: var.$dark-1;
          text-align: center;
        }

        &-image {
          height: 60px;
          margin-top: 15px;

          img {
            height: 100%;
          }
        }

        &-subtitle {
          @include mixins.font-14px-20lh-Regular;
          color: var.$home-subtitle;
        }

        @media #{var.$medium}, #{var.$small} {
          flex: 0 50%;
        }

        @media #{var.$small} {
          padding: 0;
        }
      }
    }

    .section-footer-text {
      @include mixins.font-20px-24lh-Bold;
      margin: 0 0 20px;
      color: var.$home-footer-text;
    }

    .section-footer-actions {
      .section-footer-action-button {
        width: 120px;
        height: 48px;
      }
    }
  }

  @media #{var.$large} {
    padding: 0 22px;
  }

  @media #{var.$medium} {
    padding: 0;
  }

  @media #{var.$small} {
    padding: 0;
  }
}
</style>
