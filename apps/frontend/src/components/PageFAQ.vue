<template>
  <section class="page_faq">
    <h2 class="page_faq-title">FAQ</h2>
    <ListDropdown v-for="(question, index) in questions" :key="index">
      <template #header>
        <h3 class="page_faq-question">
          <ListItem
            icon-class="fa-solid fa-question fa-sm"
            :title="question.question"
          />
        </h3>
      </template>

      <template #items>
        <p class="page_faq-answer">{{ question.answer }}</p>
      </template>
    </ListDropdown>
  </section>
</template>

<script lang="ts">
import {
  computed,
  defineComponent,
  onMounted,
  SetupContext,
  watch
} from '@vue/composition-api';
import ListDropdown from '@/uikit/ListDropdown.vue';
import ListItem from '@/uikit/ListItem.vue';
import { PageFAQQuestion } from '@/components/component.types';

export default defineComponent({
  components: {
    ListDropdown,
    ListItem
  },
  props: {
    questions: {
      type: Array as () => PageFAQQuestion[],
      default: () => []
    }
  },
  setup(props: any, context: SetupContext) {
    const { emit } = context;

    const structuredDataFAQ = computed(() => {
      return {
        '@type': 'FAQPage',
        mainEntity: props.questions.map((question: PageFAQQuestion) => ({
          '@type': 'Question',
          name: question.question,
          acceptedAnswer: {
            '@type': 'Answer',
            text: question.answer
          }
        }))
      };
    });

    watch(
      () => props.questions,
      () => {
        emit('structured-data-ready', structuredDataFAQ.value);
      }
    );

    onMounted(() => {
      emit('structured-data-ready', structuredDataFAQ.value);
    });

    return {};
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.page_faq {
  margin: 60px 0 40px;
  &-title {
    margin-bottom: 24px;
    @include mixins.font-28px-38lh-Black;
    text-align: center;
  }
  .list-item {
    padding: 20px 0;
  }
  &-answer {
    padding: 20px 0;
    @include mixins.font-16px-22lh-Regular;

    @media #{var.$small} {
      text-align: center;
    }
  }
}
</style>
