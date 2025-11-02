import { computed, Ref, ref, ComputedRef, watch } from '@vue/composition-api';
import EventBus from '@/shared/services/eventBus';
import { Nullable } from '@/typings/global';

export interface IAvatarManager {
  avatarImageUrl: Ref<string>;
  replaceAvatar(imageUrl: string): void;
  unsubscribeFromEvents: Nullable<Function>;
  unsubscribeFromActions: Nullable<Function>;
  deconstruct(): void;
}

export function useAvatarManager(root: Object): IAvatarManager {
  /**
   * Avatar image URL
   */
  const avatarImageUrl = ref<string>('');
  const user: ComputedRef = computed<any>(
    () => globalThis.$store.getters['$_app/user']
  );

  watch(
    () => user.value,
    () => {
      if (user.value && user.value.avatar_image) {
        avatarImageUrl.value = user.value.avatar_image;
      }
    },
    { immediate: true }
  );

  /**
   * Replaces the avatar image with the specified image URL
   */
  function replaceAvatar(imageUrl: string): void {
    avatarImageUrl.value = imageUrl;
  }

  const $this: IAvatarManager = {
    avatarImageUrl,
    replaceAvatar,
    unsubscribeFromEvents: null,
    unsubscribeFromActions: null,
    deconstruct() {
      // Unsubscribes from events
      if (this.unsubscribeFromEvents) {
        this.unsubscribeFromEvents();
      }
      // Unsubscribes from actions
      if (this.unsubscribeFromActions) {
        this.unsubscribeFromActions();
      }
    }
  };

  useEvents($this);

  return $this;
}

function useEvents($this: IAvatarManager): void {
  /**
   * Avatar image was updated in the Account Settings
   */
  function _avatarUpdated(imageUrl: string): void {
    $this.replaceAvatar(imageUrl);
  }

  // Subscribes to events
  const eventsMapping = {
    avatarUpdated: _avatarUpdated
  };
  Object.entries(eventsMapping).forEach(([event, handler]) =>
    EventBus.$on(event, handler)
  );
  $this.unsubscribeFromEvents = (): void =>
    Object.keys(eventsMapping).forEach(event => EventBus.$off(event));
}
