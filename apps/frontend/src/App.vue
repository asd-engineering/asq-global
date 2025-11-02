<template>
  <div id="app">
    <WMModal
      v-model="showServiceWorkerPrompt"
      :has-close-button="false"
      class="new-version"
    >
      <h1>
        {{
          $t('common.service_worker.update_message', {
            count: initialCountDown
          })
        }}
      </h1>
      <WMButton
        icon-class-name="fa-solid fa-check fa-sm"
        small
        @click="updateServiceWorker"
      >
        <span style="margin-left: 5px"
          >{{ $t('common.service_worker.update') }} ({{ countdown }})</span
        >
      </WMButton>
    </WMModal>
    <PortalTarget name="imageViewer" />
    <router-view />
  </div>
</template>

<script lang="ts">
import {
  defineComponent,
  onMounted,
  reactive,
  ref,
  onBeforeUnmount,
  computed,
  watchEffect,
  watch,
  SetupContext,
  onUnmounted,
  ComputedRef
} from '@vue/composition-api';
import EventBus from '@/shared/services/eventBus';
import loadHelper from '@/quality/load-helper';
import useLanguageManager from '@/i18n/languageManager';
import { PortalTarget } from 'portal-vue';
import { useMeta } from '@/shared/composables/useMeta';
import { VueGtmPlugin } from 'vue-gtm';
import {
  useAuthorized,
  UseAuthorizedType
} from '@/shared/composables/useAuthorized';
import { Nullable, Undefined } from '@/typings/global';
import { StreamChat } from 'stream-chat';
import { provideToast } from 'vue-toastification/composition';
import toastOptions from '@/config/plugins/vueToastificationOptions';

export const SITE_URL = process.env.VUE_APP_SITE_URL;
export const STORYBLOK_PUBLIC_KEY = process.env.VUE_APP_STORYBLOK_PUBLIC_KEY;
export const STORYBLOK_DRAFT_KEY = process.env.VUE_APP_STORYBLOK_DRAFT_KEY;

type UseChatType = ReturnType<typeof useChat>;

export default defineComponent({
  components: {
    PortalTarget
  },
  setup(_: any, context: SetupContext) {
    const { root } = context;
    const showServiceWorkerPrompt = ref<boolean>(false);
    const initialCountDown = 10;
    const countdown = ref<number>(initialCountDown); // seconds
    const isAuthorized: UseAuthorizedType = useAuthorized();
    const chat = ref<Nullable<UseChatType>>(null);
    const user = computed<any>(() => globalThis.$store.getters['$_app/user']);

    provideToast(toastOptions);

    const token: ComputedRef<Undefined<string>> = computed(
      () => globalThis.$store?.state.authentication.accessToken || undefined
    );

    watch(
      () => token.value,
      (newToken: Undefined<string>, oldToken: Undefined<string>) => {
        if (
          newToken &&
          newToken !== oldToken &&
          oldToken === undefined &&
          !user.value
        ) {
          globalThis.$store.dispatch('$_app/refetchUser');
        }
      },
      { immediate: true }
    );

    const useChat = (): void => {
      const chatAPIToken = process.env.VUE_APP_PUBLIC_STREAM_CHAT_TOKEN || '';
      const initChat = async () => {
        const newChatInstance: StreamChat = new StreamChat(chatAPIToken);
        await newChatInstance?.connectUser(
          {
            id: user.value.chat_user_id,
            name: user.value.first_name || '',
            image: user.value.avatar_image || ''
          },
          user.value.chat_token
        );
        chat.value = newChatInstance;
      };
      initChat();
    };

    watch(
      () => [isAuthorized.value, user.value],
      () => {
        if (isAuthorized.value && user.value && user.value.chat_token) {
          useChat();
        }
        if (!isAuthorized.value && chat.value) {
          chat.value.disconnectUser(5000);
        }
      },
      { immediate: true }
    );

    watch(
      () => chat.value,
      () => {
        if (chat.value) {
          globalThis.$store.commit('$_app/SET_CHAT', chat.value);
        }
      },
      { immediate: true }
    );

    onUnmounted(() => {
      if (chat.value) {
        chat.value.disconnectUser(5000);
      }
    });

    // Service Worker
    if (globalThis.$workbox) {
      globalThis.$workbox.addEventListener('waiting', () => {
        if (globalThis.Cypress) return;

        showServiceWorkerPrompt.value = true;
      });
    }

    const updateServiceWorker = async (): Promise<any> => {
      if (globalThis.Cypress) return;

      showServiceWorkerPrompt.value = false;
      await globalThis.$workbox.messageSW({ type: 'SKIP_WAITING' });
    };

    const startCountdown = async (): void => {
      let intervalId = setInterval(() => {
        if (countdown.value > 0) {
          countdown.value -= 1;
        } else {
          clearInterval(intervalId);
          updateServiceWorker();
          countdown.value = initialCountDown;
        }
      }, 1000); // Decrease countdown every second
    };

    watch(
      () => showServiceWorkerPrompt.value,
      async () => {
        if (showServiceWorkerPrompt.value) {
          await startCountdown();
        }
      },
      { immediate: true }
    );

    EventBus.$on('appMounted', () => {
      console.log('[App has been mounted]: ', new Date());
    });

    EventBus.$on('userRoleSwitch', isBooker => {
      localStorage.setItem('user_role', isBooker ? 'Booker' : 'Vendor');
    });

    // Here we invoke the language Manager. All locale switching logic depends on this instance.
    const languageManager = reactive(useLanguageManager(root));

    const loading = computed(() => {
      // Prevent loader from running
      if (globalThis.Cypress) return;

      return globalThis.$store.getters['loader/loadingState'];
    });

    const storyBlokTokenLoaded = computed(() => STORYBLOK_DRAFT_KEY);

    watchEffect(() => {
      if (storyBlokTokenLoaded.value && (root as any).$storyblok) {
        (root as any).$storyblok.init({
          accessToken: storyBlokTokenLoaded.value,
          customParent: `${SITE_URL}`
        });
      }
    });

    const updateMeta = (): void => {
      useMeta({
        title: root.$i18n.t('meta.general.title_tag'),
        description: root.$i18n.t('meta.general.description_tag'),
        url: `${SITE_URL}${window.location.pathname}`,
        imageUrl:
          'https://media.asq.global/gallery/assets/home/logo_8_new_Y9FP-Fb5m.png?tr=h-200',
        noIndex: !!SITE_URL?.includes('zone'),
        keywords: root.$i18n
          .t('meta.general.meta_keywords', {
            returnObjects: true
          })
          .map((keyword: string) => keyword)
          .join(',')
      });
    };

    watch(
      () => root.$route,
      (newRoute, oldRoute) => {
        if (
          newRoute.path !== oldRoute.path &&
          ['/', '/en'].includes(newRoute.path)
        ) {
          updateMeta();
        }
      }
    );

    onMounted(() => {
      globalThis.$store.dispatch('initStore');

      EventBus.$emit('appMounted');
      window.addEventListener(
        'beforeunload',
        () => {
          EventBus.$emit('unloading');
        },
        true
      );

      if (process.env.ENABLE_SUPPORT_MODAL === 'enabled') {
        loadHelper();
      }

      // https://docs.prerender.io/article/11-best-practices
      document.onreadystatechange = () => {
        if (document.readyState == 'complete') {
          window.prerenderReady = true;
        }
      };

      globalThis.$gtm = root.$gtm as VueGtmPlugin;
      updateMeta();
    });

    onBeforeUnmount(() => {
      EventBus.$off('appMounted');
      EventBus.$off('unloading');
      EventBus.$off('userRoleSwitch');

      languageManager.deconstruct();
    });

    return {
      countdown,
      initialCountDown,
      isAuthorized,
      loading,
      showServiceWorkerPrompt,
      updateServiceWorker
    };
  }
});
</script>

<style lang="scss">
@use 'src/shared/scss/index.scss';
@use 'src/shared/scss/base/var.scss';
@use 'src/shared/scss/base/mixins.scss';
// Standard CSS @import can be used
@import './assets/css/helpers.css';
@import './assets/css/icons/style.css';

.new-version {
  .modal__popup {
    width: 80%;

    h1 {
      @include mixins.font-20px-26lh-Regular;
      margin-bottom: 25px !important;
      text-align: center;

      @media #{var.$small} {
        font-weight: normal !important;
      }
    }
  }
}

// overrides default vue-toastification styles
.toast-message {
  &-error {
    background-color: var.$red-1 !important;
  }

  &-info {
    background-color: var.$blue-1 !important;
  }

  &-success {
    background-color: var.$green-4 !important;
  }
}
</style>
