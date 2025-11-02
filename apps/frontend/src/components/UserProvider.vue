<script lang="tsx">
import { defineComponent, computed } from '@vue/composition-api';
import useUserRoles, {
  UseUserRolesType
} from '@/shared/composables/useUserRoles';
import { UserRoleState } from '@/generated-types/graphql.types';

export default defineComponent({
  props: {
    role: {
      type: [
        String as () => UserRoleState | 'admin',
        Array as () => Array<UserRoleState | 'admin'>
      ],
      default: () => ''
    }
  },
  setup(props) {
    const access: UseUserRolesType = useUserRoles();
    const user = computed<any>(() => globalThis.$store.getters['$_app/user']);

    return {
      access: computed(() => {
        if (Array.isArray(props.role)) {
          if (!props.role.includes('admin') && user.value?.is_admin) {
            return false;
          }
          return !!props.role.find(role =>
            role === 'admin' ? user.value?.is_admin : access.value[role]
          );
        }
        return props.role === 'admin'
          ? user.value?.is_admin
          : access.value[props.role];
      })
    };
  },
  render(_h) {
    return this.$scopedSlots?.default?.({ access: this.access });
  }
});
</script>
