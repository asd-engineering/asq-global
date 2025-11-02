<template>
  <div class="organisations-block">
    <vueper-slides
      v-if="organisations && organisations.length > 5"
      :visible-slides="visibleSlides"
      autoplay
      class="organisations-slider no-shadow"
      :bullets="false"
      :arrows="false"
      :duration="3000"
      :touchable="false"
      :lazy="true"
      infinite
    >
      <vueper-slide
        v-for="(organisation, key) in organisations"
        :key="key"
        class="organisations-slider__item"
        @click.native="goToOrganisationPage(organisation.slug)"
      >
        <template #content>
          <img
            class="organisations-slider__item-logo"
            :src="
              organisation.logo && organisation.logo.image_url
                ? `${organisation.logo.image_url}?tr=w-100,h-50,cm-pad_resize`
                : '/img/common/logo-placeholder.png'
            "
            alt="Collection image"
            loading="lazy"
            :width="100"
            :height="50"
          />
        </template>
      </vueper-slide>
    </vueper-slides>
    <router-link
      v-for="(organisation, key) in organisations"
      v-else
      :key="key"
      :class="[
        'organisations-block__item',
        { last: key === organisations.length - 1 }
      ]"
      :to="
        useGetLocalizedPath(
          `${OrganisationRoutes.ORGANISATION}${organisation.slug}`
        )
      "
      target="_blank"
    >
      <img
        :src="
          organisation.logo && organisation.logo.image_url
            ? `${organisation.logo.image_url}?tr=w-100,h-50,cm-pad_resize`
            : '/img/common/logo-placeholder.png'
        "
        alt="Collection logo"
        loading="lazy"
        :width="100"
        :height="50"
      />
    </router-link>
  </div>
</template>

<script lang="ts">
import { defineComponent, computed, SetupContext } from '@vue/composition-api';
import { useGetLocalizedPath } from '@/util/globalHelpers';
import { Collection } from '@/generated-types/graphql.types';
import { OrganisationRoutes } from '@/Organisation/organisation.const';

export default defineComponent({
  props: {
    organisations: {
      type: Array as () => Collection[],
      default: () => []
    }
  },
  setup(props: any, context: SetupContext) {
    const { root } = context;
    const visibleSlides = computed<number>(() => {
      return root.$mq.phone ? 2 : 5;
    });

    const goToOrganisationPage = (slug: string): void => {
      let route = globalThis.$router.resolve({
        path: useGetLocalizedPath(`${OrganisationRoutes.ORGANISATION}${slug}`)
      });
      window.open(route.href, '_blank');
    };

    return {
      visibleSlides,
      OrganisationRoutes,
      goToOrganisationPage,
      useGetLocalizedPath
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/mixins';
@use 'src/shared/scss/base/var';

.organisations-slider {
  height: 55px;
  width: 100%;
  position: relative;

  &__item {
    display: flex;
    height: 60px;
    flex-direction: column;
    justify-content: center;
    box-shadow: 1px 0 0 0 var.$gray-border;

    &-logo {
      min-height: 20px;
      max-height: 50px;
      display: flex;
      margin: auto;
    }
  }
}

.organisations-block {
  overflow: hidden;
  display: flex;
  flex-wrap: wrap;
  margin: 10px auto;
  padding: 20px;
  background: var.$white;
  max-width: 100%;
  border: var.$border-1-gray;
  box-shadow: var.$shadow-dark-2;
  position: relative;

  @media #{var.$small} {
    width: auto;
  }

  &__item {
    flex: 1;
    display: flex;
    justify-content: center;
    align-items: center;
    padding: 0 3%;
    box-shadow: 1px 0 0 0 var.$gray-border;

    @media #{var.$medium} {
      box-shadow: none;
      margin: 10px;
    }

    @media #{var.$small} {
      flex: 1 1 100%;
    }

    img {
      max-width: 100%;
      max-height: 150px;
      object-fit: contain;
    }
  }

  .last {
    box-shadow: none;
  }
}
</style>
