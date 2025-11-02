<script lang="tsx">
import { defineComponent } from '@vue/composition-api';
import {
  useAuthorized,
  UseAuthorizedType
} from '@/shared/composables/useAuthorized';
import { UserRoleState } from '@/generated-types/graphql.types';
import UserProvider from '@/components/UserProvider.vue';

const Access = defineComponent({
  props: {
    role: {
      type: [
        String as () => UserRoleState | 'admin',
        Array as () => Array<UserRoleState | 'admin'>
      ],
      default: () => null
    },
    authorized: {
      type: Boolean,
      default: true
    }
  },
  setup() {
    const isAuthorized: UseAuthorizedType = useAuthorized();

    return { isAuthorized };
  },
  render(h) {
    if (
      (this as any).isAuthorized === (this as any).authorized &&
      !(this as any).role
    ) {
      return (this as any).$slots.default;
    }

    if (
      (this as any).isAuthorized &&
      (this as any).authorized &&
      (this as any).role
    ) {
      return (
        <UserProvider
          role={(this as any).role}
          scopedSlots={{
            default: ({ access }) => {
              return access ? (this as any).$slots.default : undefined;
            }
          }}
        />
      );
    }

    return null;
  }
});

export default Access;
</script>
