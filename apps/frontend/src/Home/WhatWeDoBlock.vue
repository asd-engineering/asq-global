<template>
  <div class="what-we-do-blocks">
    <div v-for="block in blocks" :key="block.img" class="what-we-do-block">
      <i :class="`what-we-do-block-img fa-thin fa-10x fa-${block.img}`"></i>
      <div class="what-we-do-block-title">
        <img
          class="what-we-do-block-title-checkmark"
          src="https://media.asq.global/gallery/assets/home/check_mark_green_uV-liuxKY.png?tr=w-80,h-80"
          alt="Check Mark Green"
        />
        <h3>{{ $t(`home.what_we_do.${block.name}.title`) }}</h3>
      </div>
      <p class="what-we-do-block-subtitle">
        {{ $t(`home.what_we_do.${block.name}.description`) }}
      </p>
    </div>
  </div>
</template>

<script lang="ts">
import { defineComponent } from '@vue/composition-api';
const blocks = [
  {
    img: 'handshake',
    name: 'connect'
  },
  {
    img: 'laptop',
    name: 'in_charge_of_account'
  },
  {
    img: 'calendar-image',
    name: 'no_double_booking'
  },
  {
    img: 'alarm-clock',
    name: 'book_directly'
  }
];
export default defineComponent({
  setup() {
    return {
      blocks
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.what-we-do-blocks {
  display: flex;
  max-width: 1200px;
  box-shadow: var.$shadow-blue-2;
  margin: 0 auto 40px auto;

  @media (max-width: 760px) {
    flex-wrap: wrap;
    justify-content: start;
  }
  .what-we-do-block {
    padding: 60px 20px 80px;
    display: flex;
    flex-direction: column;
    text-align: center;
    width: 25%;
    box-sizing: border-box;
    &:nth-child(odd) {
      background-color: var.$blue-4;
    }
    @media #{var.$small} {
      padding: 60px 10px;
    }
    @media (max-width: 760px) {
      padding: 20px 10px;
      width: 50%;
      &:nth-child(4) {
        background-color: var.$blue-4;
      }
      &:nth-child(3) {
        background-color: var.$white;
      }
    }
    &-img {
      margin-bottom: 20px;
      @media #{var.$small} {
        font-size: 6em;
      }
      @media (max-width: 760px) {
        margin-bottom: 10px;
      }
      @media #{var.$small-s} {
        font-size: 4em;
      }
    }
    &-title {
      display: flex;
      margin-bottom: 10px;
      height: 170px;
      @media #{var.$small} {
        height: 136px;
      }
      @media (max-width: 760px) {
        height: 128px;
      }
      @media #{var.$small-s} {
        height: 100px;
      }
      &-checkmark {
        height: 80px;
        width: 80px;
        @media #{var.$small} {
          height: 60px;
          width: 60px;
        }
        @media #{var.$small-s} {
          height: 40px;
          width: 40px;
        }
      }
      h3 {
        position: relative;
        left: -20px;
        margin-top: 44px;
        text-align: left;
        @include mixins.font-20px-24lh-Bold;
        @media #{var.$small} {
          margin-top: 32px;
          @include mixins.font-16px-22lh-Bold;
        }
        @media #{var.$small-s} {
          margin-top: 18px;
          left: -8px;
          @include mixins.font-14px-20lh-Medium;
        }
      }
    }

    &-subtitle {
      @include mixins.font-16px-22lh-Regular;
      @media #{var.$small} {
        @include mixins.font-14px-20lh-Regular;
      }
      @media #{var.$small-s} {
        @include mixins.font-12px-16lh-Regular;
      }
    }
  }
}
</style>
