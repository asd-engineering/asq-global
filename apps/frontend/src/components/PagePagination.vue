<template>
  <div class="page-pagination">
    <WMButton
      data-gtm="pagination_prev_page_button"
      small
      icon-class-name="fa-solid fa-angle-left fa-2xl"
      icon-only
      :disabled="value === 1"
      @click="prevPage"
    />
    <div class="page-pagination__pages">
      <p
        :class="['page-pagination__page', { active: value === 1 }]"
        @click="selectPage(1)"
      >
        1
      </p>
      <p v-if="filteredPages[0] > 2" class="dots">...</p>
      <p
        v-for="page in filteredPages"
        :key="page"
        :class="['page-pagination__page', { active: value === page }]"
        @click="selectPage(page)"
      >
        {{ page }}
      </p>
      <p
        v-if="pages - filteredPages[filteredPages.length - 1] > 1"
        class="dots"
      >
        ...
      </p>
      <p
        :class="['page-pagination__page', { active: value === pages }]"
        @click="selectPage(pages)"
      >
        {{ pages }}
      </p>
    </div>
    <WMButton
      data-gtm="pagination_next_page_button"
      small
      icon-class-name="fa-solid fa-angle-right fa-2xl"
      icon-only
      :disabled="value === pages"
      @click="nextPage"
    />
  </div>
</template>

<script lang="ts">
import { defineComponent, computed } from '@vue/composition-api';

export default defineComponent({
  props: {
    value: {
      type: Number,
      default: 1
    },
    pages: {
      type: Number,
      default: 1
    },
    pagesToShow: {
      type: Number,
      default: 3
    }
  },
  setup(props, context) {
    /**
     * Creating an array of pages based on prop @pagesToShow
     */
    const filteredPages = computed(() => {
      let diff = props.pagesToShow / 2;
      let pages = [...Array(props.pages + 1).keys()].slice(2, -1);

      if (pages.length > props.pagesToShow) {
        let start = props.value - pages[0];
        let end = props.value - pages[pages.length - 1];
        let prePages: number[] = [];
        if (start < diff) {
          prePages = pages.slice(0, props.pagesToShow);
        } else if (end >= -diff) {
          prePages = pages.slice(-props.pagesToShow);
        } else {
          prePages = pages.filter(page => {
            let diffPage = props.value - page;
            return diffPage < 0 ? Math.abs(diffPage) <= diff : diffPage < diff;
          });
        }
        if (pages[pages.length - 1] - prePages[prePages.length - 1] === 1) {
          prePages.push(pages[pages.length - 1]);
        }
        if (prePages[0] === 3) {
          prePages.unshift(2);
        }
        return prePages;
      }

      return pages;
    });

    // Previous page button click event
    const prevPage = () => {
      if (props.value > 1) context.emit('input', props.value - 1);
    };

    // Next page button click event
    const nextPage = () => {
      if (props.value < props.pages) context.emit('input', props.value + 1);
    };

    // Page button click event
    const selectPage = (page: number) => {
      context.emit('input', page);
    };

    return {
      prevPage,
      nextPage,
      selectPage,
      filteredPages
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.page-pagination {
  display: flex;
  justify-content: space-between;
  margin: 30px;
  @media #{var.$small} {
    margin: 30px 0;
  }

  &__pages {
    display: flex;
    flex-wrap: wrap;
    justify-content: center;

    .active {
      background-color: var.$blue-1;
      color: var.$white;
      pointer-events: none;
    }
  }

  &__prev,
  &__next,
  &__page {
    cursor: pointer;
    border: var.$border-1-dark-4;
    box-shadow: var.$shadow-dark-1;
    color: var.$dark-2;
    &:hover {
      box-shadow: var.$shadow-dark-2;
    }
  }

  .ui-button {
    height: 50px;
    width: 50px;
    border-radius: 50%;
  }

  &__page {
    padding: 7px 17px;
    margin: 5px;
    @include mixins.font-16px-22lh-Medium;
  }

  .disabled {
    opacity: 0.3;
    pointer-events: none;
  }

  .dots {
    margin: 0 10px;
    line-height: 48px;
    font-size: 24px;
  }
}
</style>
