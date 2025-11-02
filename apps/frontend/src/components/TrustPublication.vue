<template>
  <div class="trustbox">
    <div class="trust-tile">{{ $t('common.known') }}</div>
    <div class="trust-items">
      <vueper-slides
        class="no-shadow ex--center-mode"
        :visible-slides="5"
        :gap="1"
        :arrows="false"
        :bullets="false"
        infinite
        :touchable="false"
        autoplay
        fixed-height
        :breakpoints="breakpoints"
      >
        <vueper-slide
          v-for="(logo, i) in logos"
          :key="i"
          class="trust-items-slider__item"
        >
          <template #content>
            <img
              :src="`${logo.filename}?tr=w-100,h-50,cm-pad_resize`"
              :alt="logo.title"
              :title="logo.title"
              :width="100"
              :height="50"
            />
          </template>
        </vueper-slide>
      </vueper-slides>
    </div>
  </div>
</template>

<script lang="ts">
import { defineComponent } from '@vue/composition-api';

export default defineComponent({
  setup() {
    return {
      breakpoints: {
        960: {
          visibleSlides: 2
        },
        375: {
          visibleSlides: 1
        }
      },
      logos: [
        {
          id: 1,
          title: 'NRC',
          filename:
            'https://media.asq.global/gallery/assets/trustitem_brands/nrc_AeRTU5dk2.png?tr=w-167,h-50'
        },
        {
          id: 2,
          title: 'Financieel Dagblad',
          filename:
            'https://media.asq.global/gallery/assets/trustitem_brands/fd_zbTFo1Wtl.png?tr=w-70,h-50'
        },
        {
          id: 3,
          title: 'Elsevier',
          filename:
            'https://media.asq.global/gallery/assets/trustitem_brands/elsevier_ng02k6SUB.png?tr=w-50,h-50'
        },
        {
          id: 4,
          title: 'RTV Noord Holland',
          filename:
            'https://media.asq.global/gallery/assets/trustitem_brands/rtvnh_x0_UPZ7lg.png?tr=w-64,h-50'
        },
        {
          id: 5,
          title: 'In Control Magazine',
          filename:
            'https://media.asq.global/gallery/assets/trustitem_brands/incontrol_7qccZhVfxB.png?tr=w-166,h-26'
        },
        {
          id: 6,
          title: 'Kerkvernieuwers',
          filename:
            'https://media.asq.global/gallery/assets/trustitem_brands/kerkvernieuwers_TVlYqduux7.png?tr=w-166,h-28'
        },
        {
          id: 7,
          title: 'Leger Des Heils',
          filename:
            'https://media.asq.global/gallery/assets/trustitem_brands/leger_1NyhzdFuYn.png?tr=h-50'
        },
        {
          id: 8,
          title: 'Inspectie Justitie en Veiligheid',
          filename:
            'https://media.asq.global/gallery/assets/trustitem_brands/ministerie_veiligheid_en_justitie_uQ8StYqM4E.png?tr=h-50,w-165'
        }
      ]
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';

.trustbox {
  margin-bottom: 50px;

  border: 2px solid var.$gray-border;
  box-shadow: var.$shadow-dark-1;
  position: relative;
  border-radius: 5px;
  padding: 20px 20px 50px;

  @media #{var.$small} {
    height: 180px;
    padding: 20px;
    z-index: -1;
  }

  .trust-tile {
    text-transform: capitalize;
    text-align: center;
    width: 100%;
    display: block;
    font-style: normal;
    font-weight: 900;
    font-size: 28px;
    line-height: 38px;
    margin-bottom: 30px;
    color: var.$dark-1;
  }

  .trust-items {
    max-width: 85%;
    margin: 0 auto;
    width: 100%;
    justify-content: center;

    .vueperslides--fixed-height {
      height: 100px;
    }

    .vueperslides__inner {
      margin-bottom: 4em !important;
    }

    .vueperslide {
      display: flex;
      justify-content: center;
      align-items: center;

      img {
        pointer-events: none;
        object-fit: contain;
        width: 100px;
        height: 50px;
      }
    }

    @media #{var.$small} {
      ::v-deep button {
        color: var.$dark-1 !important;
      }
    }

    @media #{var.$small-base} {
      .vueperslides--fixed-height {
        height: 50px;

        &.vueperslides--bullets-outside {
          margin: 0;
        }
      }
    }

    &-slider {
      height: 55px;
      width: 100%;
      position: relative;

      &__item {
        display: flex;
        height: 60px;
        flex-direction: column;
        justify-content: center;
        box-shadow: 1px 0 0 0 var.$gray-border;

        img {
          transition: all 1000ms;
          filter: grayscale(100%);
          text-align: center;

          @media #{var.$small} {
            filter: none;
          }
        }

        &:hover img {
          transition: all 1000ms;
          filter: none;
        }
      }
    }
  }
}
</style>
