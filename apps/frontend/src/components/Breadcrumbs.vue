<template>
  <nav
    v-if="links.length"
    itemscope="itemscope"
    itemtype="https://schema.org/breadcrumb"
  >
    <ul
      class="breadcrumbs"
      itemscope="itemscope"
      itemtype="https://schema.org/BreadcrumbList"
    >
      <li
        v-for="(link, key) of links"
        :key="`${SITE_URL}${useGetLocalizedPath(link.to)}`"
        class="breadcrumbs-list"
        itemprop="itemListElement"
        itemscope="itemscope"
        itemtype="https://schema.org/ListItem"
      >
        <meta itemprop="position" :content="key + 1" />
        <span
          v-if="link.disabled || link.unavailable"
          :class="[
            'breadcrumbs__link',
            {
              'breadcrumbs__link--disabled': link.disabled,
              'breadcrumbs__link--unavailable': link.unavailable,
              'breadcrumbs__link--active': link.active
            }
          ]"
          itemprop="name"
        >
          {{ link.isStatic ? $t(link.title) : link.title }}
        </span>
        <router-link
          v-else
          class="breadcrumbs__link"
          :to="useGetLocalizedPath(link.to)"
          itemprop="item"
        >
          <span itemprop="name">{{
            link.isStatic ? $t(link.title) : link.title
          }}</span>
        </router-link>
        <i
          v-if="key !== links.length - 1"
          class="fa-solid fa-angle-right fa-sm breadcrumbs__icon"
        />
      </li>
    </ul>
  </nav>
</template>

<script lang="ts">
import {
  computed,
  defineComponent, onMounted,
  SetupContext,
  watch
} from '@vue/composition-api';
import { StepLink } from '@/components/component.types';
import { useGetLocalizedPath } from '@/util/globalHelpers';
import { SITE_URL } from '@/App.vue';
import EventBus from '@/shared/services/eventBus';

export default defineComponent({
  props: {
    links: {
      type: Array as () => StepLink[],
      default: () => []
    }
  },
  setup(props, context: SetupContext) {
    const { root } = context;

    const structuredDataBreadcrumbs = computed(() => {
      const links = [...props.links].reverse();
      return {
        '@type': 'BreadcrumbList',
        numberOfItems: links.length,
        itemListElement: links.map((link: StepLink, index, arr) => ({
          '@type': 'ListItem',
          position: arr.length - index,
          item: {
            '@id': `${SITE_URL}${useGetLocalizedPath(link.to)}`,
            name: link.isStatic ? root.$i18n.t(link.title) : link.title
          }
        }))
      };
    });
    watch(
      () => props.links,
      () => {
        if (props.links.length) {
          setTimeout(() => {
            EventBus.$emit(
              'onBreadcrumbsReady',
              structuredDataBreadcrumbs.value
            );
          }, 1000);
        }
      },
      { immediate: true, deep: true }
    );

    return { useGetLocalizedPath, SITE_URL };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/mixins';
@use 'src/shared/scss/base/var';

.breadcrumbs {
  height: fit-content;
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  box-sizing: border-box;
  @media #{var.$medium, var.$large} {
    margin-left: 10px;
  }
  @media #{var.$small} {
    padding: 0 16px;
    width: 100%;
  }
  &__icon {
    margin: 0 8px;
    &::v-deep i {
      color: var.$dark-3;
    }
  }
  &-list {
    list-style: none;

    @media #{var.$small} {
      margin: 10px 0;
    }
  }
  &__link {
    @include mixins.font-14px-20lh-Medium;
    text-transform: capitalize;
    @media #{var.$small} {
      @include mixins.font-14px-20lh-Regular;
      font-weight: 500;
    }
    &:hover {
      color: var.$blue-1;
    }
    &--unavailable {
      color: var.$dark-1;

      &:hover {
        color: var.$dark-1;
      }
    }
    &--disabled {
      cursor: not-allowed;
      text-decoration: underline;
      color: var.$dark-3;

      &:hover {
        color: var.$dark-3;
      }
    }
    &--active {
      color: var.$blue-1;

      &:hover {
        color: var.$blue-1;
      }
    }
  }
}
</style>
