<template>
  <div class="page seo-pages-header">
    <Breadcrumbs :links="links" />
  </div>
</template>

<script lang="ts">
import {
  defineComponent,
  ref,
  watch,
  SetupContext
} from '@vue/composition-api';
import Breadcrumbs from '@/components/Breadcrumbs.vue';
import { StepLink } from '@/components/component.types';

const steps: Array<StepLink & { params?: any }> = [
  {
    to: '',
    title: 'geo_pages.breadcrumbs.home',
    disabled: false,
    isStatic: true
  },
  {
    to: 'locations',
    title: 'geo_pages.breadcrumbs.locations',
    disabled: true,
    isStatic: true
  },
  {
    to: 'locations/:region',
    title: 'geo_pages.breadcrumbs.regions',
    disabled: true,
    isStatic: true
  },
  {
    to: 'locations/:region/:city',
    title: 'geo_pages.breadcrumbs.city',
    disabled: true,
    isStatic: true
  }
];
export default defineComponent({
  components: {
    Breadcrumbs
  },
  setup(_: any, context: SetupContext) {
    const { root } = context;
    let links = ref(steps);

    watch(
      () => root.$route,
      () => {
        const { region, city, tag } = root.$route.params;

        if (region) {
          links.value[2].title = region;
          links.value[2].isStatic = false;
          links.value[1].disabled = false;
        } else {
          links.value[2].title = 'geo_pages.breadcrumbs.regions';
          links.value[2].isStatic = true;
          links.value[1].disabled = true;
        }
        if (city) {
          links.value[3].title = !tag ? city : `${tag} ${city}`;
          links.value[3].isStatic = false;
          links.value[3].to = `locations/${region}/${city}`;
          links.value[2].to = `locations/${region}`;
          links.value[2].disabled = false;
          links.value[2].isStatic = false;
        } else {
          links.value[3].title = 'geo_pages.breadcrumbs.city';
          links.value[3].isStatic = true;
          links.value[2].disabled = true;
        }
      },
      { immediate: true }
    );

    return {
      links
    };
  }
});
</script>

<style lang="scss" scoped>
.seo-pages-header {
  box-sizing: border-box;
  margin-bottom: 10px;
}
</style>
