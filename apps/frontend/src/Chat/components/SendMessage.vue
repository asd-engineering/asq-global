<template>
  <section class="chat-send">
    <form class="chat-send-form" @submit.prevent="handleSubmit($v.form)">
      <div class="chat-send-form__main">
        <WMTextArea
          v-model="$v.form.message.$model"
          class="chat-send__input"
          :placeholder="$t('chat.input.placeholder')"
          :rows="3"
          :max-length="maxMessageLength"
          @input="handleChatInput"
          @submit="handleSubmit($v.form)"
        />
        <WMButton
          class="chat-send__button"
          type="submit"
          small
          borderless
          icon-class-name="fa-solid fa-paper-plane fa-xs"
        />
      </div>
      <span class="remaining-symbols">{{
        $t('chat.input.remaining_symbols', { count: remainingSymbols })
      }}</span>
    </form>
  </section>
</template>

<script lang="ts">
import { defineComponent, ref } from '@vue/composition-api';
import { validationMixin } from 'vuelidate';
import { required } from 'vuelidate/lib/validators';

export default defineComponent({
  mixins: [validationMixin],
  validations: {
    form: {
      message: {
        required
      }
    }
  },
  setup(_, { emit }) {
    const form = ref({
      message: ''
    });
    const maxMessageLength = ref(500);
    const remainingSymbols = ref(maxMessageLength.value);

    const handleChatInput = (event): void => {
      // emit typing event
      emit('typing');

      // show how many symbols left for typing
      remainingSymbols.value = maxMessageLength.value - event.length;
    };

    const handleSubmit = form => {
      if (form.$error) {
        return;
      }
      emit('submit', form.message.$model);
      form.$reset();
      form.message.$model = '';
      remainingSymbols.value = maxMessageLength.value;
    };
    return {
      form,
      maxMessageLength,
      remainingSymbols,
      handleChatInput,
      handleSubmit
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';

.chat-send {
  padding: 32px 40px 32px;
  background-color: var.$gray-bg;
  border-top: var.$border-1-dark-4;
  @media #{var.$small} {
    padding: 0;
    background-color: transparent;
    border: 0;
    width: 100%;
  }
  &-form {
    position: relative;

    &__main {
      display: flex;
      flex-direction: row;
      align-items: center;
    }

    .remaining-symbols {
      margin-bottom: 28px;
      font-style: italic;
      color: var.$dark-3;
    }
  }
  &__button {
    transform: translateY(-50%);
    font-size: 25px !important;
    top: 15px;

    i {
      color: var.$dark-4;
    }
  }
  &__input {
    width: 100%;
    margin-bottom: 5px;
  }

  &__input::v-deep textarea {
    @media #{var.$small} {
      border-radius: 0;
      box-shadow: var.$shadow-dark-3;
      border-top: var.$border-1-dark-4;
    }
  }
}
</style>
