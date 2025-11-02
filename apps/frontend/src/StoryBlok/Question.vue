<template>
  <div v-editable="blok" class="storyblok-question">
    <Accordion>
      <template #header="{ collapsed }">
        <div class="storyblok-question__heading">
          <p>
            {{ blok.question }}
          </p>
          <i
            :class="[
              {
                'fa-solid fa-chevron-up fa-sm': !collapsed,
                'fa-solid fa-chevron-down fa-sm': collapsed
              }
            ]"
          />
        </div>
      </template>
      <template #body>
        <p class="storyblok-question__body">
          {{ blok.answer }}
        </p>
      </template>
    </Accordion>
  </div>
</template>

<script lang="ts">
import { defineComponent } from '@vue/composition-api';
import { StoryblokType } from '@/StoryBlok/storyblok.types';
import Accordion from '@/components/Accordion.vue';

export default defineComponent({
  components: {
    Accordion
  },
  props: {
    blok: {
      type: Object as () => StoryblokType,
      default: null
    }
  }
});
</script>
<style lang="scss" scoped>
@use 'src/shared/scss/base/mixins';
@use 'src/shared/scss/base/var';

.storyblok-question {
  box-sizing: border-box;
  padding: 0 20px;
  flex: 50%;
  list-style: none;
  @media #{var.$small} {
    flex: 100%;
    padding: 0;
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
}
</style>
