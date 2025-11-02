<template>
  <main class="team column is-7">
    <div class="team-container">
      <section v-if="teamMembers && teamMembers.length" class="team-members">
        <p>
          {{ $t('team.your_teammates') }}
        </p>
        <ul class="team-members-list">
          <li
            v-for="member in teamMembers"
            :key="member.email"
            class="team-members-list__item"
          >
            <WMInput
              data-gtm="team_members_delete_input"
              :value="member.email"
              right-icon-class="fa-solid fa-trash fa-xs"
              :disabled="!member.account_id"
              :readonly="!!member.account_id"
              @icon="deleteTeamMember(member.email)"
            />
          </li>
        </ul>
      </section>
      <section class="team-invitations">
        <h1>
          {{ $t('team.title') }}
        </h1>
        <Tip class="team__tip"> {{ $t('team.note') }}</Tip>
        <form
          class="team-invitations-form"
          @submit.prevent="inviteMembers($v.members)"
        >
          <label>{{ $t('team.enter_emails') }}</label>
          <ul class="team-members-invitation-list">
            <li
              v-for="(item, index) in $v.members.$each.$iter"
              :key="index"
              class="team-members-invitation-list__item"
            >
              <WMInput
                v-model="item.email.$model"
                data-gtm="team_members_new_member_input"
                class="team-invitations__field"
                placeholder="example@mail.com"
                :error="errors.fields.email"
                :right-icon-class="`${
                  index === $v.members.$model.length - 1
                    ? 'fa-solid fa-trash fa-xs'
                    : 'fa-solid fa-plus-circle fa-xs'
                }`"
                @icon="toggleMember(index)"
              />
              <i
                v-if="+index"
                class="fa-solid fa-circle-xmark fa-lg"
                @click="removeMember(index)"
              />
            </li>
          </ul>
          <Tip v-if="errors.general" class="team-invitations__error">
            {{ errors.general }}
          </Tip>
          <WMButton
            data-gtm="team_members_send_invitation_button"
            straight
            :icon-class-name="`${
              timer > 0 ? '' : 'fa-solid fa-envelope fa-lg'
            }`"
            :disabled="timer > 0"
          >
            <span v-if="!timer" style="margin-left: 5px"
              >{{ $t('team.send_invites') }}
            </span>
            <span v-else
              >{{ $t('code_verify.button_label_resend_timer') }} 00:{{
                timeZero(timer)
              }}</span
            >
          </WMButton>
        </form>
      </section>
    </div>
    <WMModal v-model="confirmation">
      <section>
        <h1 style="text-align: center">
          {{ $t('team.confirmation.heading') }}
        </h1>
        <p class="team-confirmation__text">
          {{
            $t('team.confirmation.text', {
              user: confirmation
            })
          }}
        </p>
        <div class="team-confirmation__actions">
          <WMButton
            data-gtm="team_members_approve_button"
            small
            color="danger"
            icon-class-name="fa-solid fa-check fa-xs"
            @click="deleteTeamMember(confirmation)"
          >
            <span style="margin-left: 5px">{{
              $t('team.confirmation.actions.approve')
            }}</span>
          </WMButton>
          <WMButton
            data-gtm="team_members_back_button"
            small
            color="accent"
            icon-class-name="fa-solid fa-arrow-left fa-xs"
            @click="confirmation = false"
          >
            <span style="margin-left: 5px">{{
              $t('team.confirmation.actions.back')
            }}</span>
          </WMButton>
        </div>
      </section>
    </WMModal>
  </main>
</template>

<script lang="ts">
import {
  computed,
  defineComponent,
  ref,
  reactive,
  SetupContext
} from '@vue/composition-api';
import Tip from '@/uikit/Tip.vue';
import { minLength, email, required } from 'vuelidate/lib/validators';
import { Validation, validationMixin } from 'vuelidate';
import {
  server,
  serverValidationMixin,
  useValidation,
  validationRules
} from '@/util/validation';
import {
  TeamMember,
  TeamMembersDocument,
  useInviteMembersMutation,
  useRemoveTeamMemberMutation,
  useTeamMembersQuery
} from '@/generated-types/graphql.types';
import { useResendTimer } from '@/util/hooks';
import { timeZero } from '@/util/filters';
import { ServerErrors } from '@/util/graphql';
import { useToast } from 'vue-toastification/composition';

const isTeamMember = (member: any): member is TeamMember =>
  member.__typename === 'TeamMember';

export default defineComponent({
  components: {
    Tip
  },
  mixins: [validationMixin, serverValidationMixin],
  validations: {
    members: {
      _email: server('_email'),
      required,
      minLength: minLength(1),
      $each: {
        email: {
          required,
          email
        }
      }
    }
  },
  setup(_: any, context: SetupContext) {
    const { root } = context;
    const { timer, startTimer } = useResendTimer(root);

    const { result } = useTeamMembersQuery({
      fetchPolicy: 'cache-and-network'
    });
    const user = computed<any>(() => globalThis.$store.getters['$_app/user']);

    const invitationMutationVariables = reactive<{ emails: string[] }>({
      emails: []
    });
    const invitationMutationOptions = reactive<{
      enabled: boolean;
      refetchQueries: any;
    }>({
      enabled: false,
      refetchQueries: [{ query: TeamMembersDocument }]
    });
    const { mutate: invitationMutation } = useInviteMembersMutation(
      invitationMutationVariables,
      invitationMutationOptions
    );

    const removeTeamMemberMutationVariables = reactive<{ email: string }>({
      email: ''
    });
    const removeTeamMemberMutationOptions = reactive({
      enabled: false,
      refetchQueries: [{ query: TeamMembersDocument }]
    });
    const { mutate: removeMemberMutation } = useRemoveTeamMemberMutation(
      removeTeamMemberMutationVariables,
      removeTeamMemberMutationOptions
    );

    const confirmation = ref<boolean | string>(false);
    const teamMembers = computed(() =>
      result.value?.all_team_members
        ?.filter(
          _user =>
            isTeamMember(_user) || _user?.account_id !== user.value?.account_id
        )
        .map(member => ({
          ...member,
          full_name: isTeamMember(member)
            ? null
            : `${member?.first_name} ${member?.last_name}`
        }))
    );

    const toast = useToast();
    const deleteTeamMember = (email: string): string | void => {
      if (!confirmation.value) return (confirmation.value = email);

      confirmation.value = false;
      removeTeamMemberMutationVariables.email = email;
      removeTeamMemberMutationOptions.enabled = !!email;
      removeMemberMutation(
        removeTeamMemberMutationVariables,
        removeTeamMemberMutationOptions
      ).then(() => {
        toast.success(root.$i18n.t('team.successfully_removed', { email: email }));
      });
    };
    const { errors, validate, serverErrors, reset } = useValidation();

    const inviteMembers = async (form: Validation) => {
      const emails = form.$model.map(({ email }) => email);
      const isFormValid = validate(form);
      if (!isFormValid || emails.length < 1) {
        errors.fields.email = validationRules.email;
        return;
      }

      invitationMutationVariables.emails = emails;
      invitationMutationOptions.enabled = true;

      await invitationMutation(
        invitationMutationVariables,
        invitationMutationOptions
      )
        .then(data => {
          const invitedUsers = data?.data?.send_teammate_invitations
            ?.map(user => user?.email)
            .join(', ');
          toast.success(root.$i18n.t('team.successfully_invited', { users: invitedUsers }));
          form.$reset();
          startTimer();
          reset();
          form.$model = [{ email: '' }];
        })
        .catch(({ graphQLErrors }) => {
          if (graphQLErrors) {
            const graphQLError = ServerErrors.extractGQLError(graphQLErrors);
            const errorKey = `team.errors.${graphQLError?.email?.error?.key}`;
            const conflictingEmailsAsText =
              graphQLError?.email?.meta?.conflicting_emails.join(', ');
            errors.general = conflictingEmailsAsText
              ? root.$i18n.t(errorKey, {
                  users: conflictingEmailsAsText.toString()
                })
              : root.$i18n.t(errorKey);
          }
        });
    };

    const members = ref([
      {
        email: ''
      }
    ]);
    /** Index is string based on vuelidate */
    const toggleMember = (index: string): void => {
      if (+index === members.value.length - 1) {
        members.value.push({ email: '' });
      } else {
        removeMember(index);
      }
    };

    const removeMember = (index: string): void => {
      members.value.splice(+index, 1);
    };

    return {
      confirmation,
      errors,
      members,
      serverErrors,
      teamMembers,
      timer,
      validate,
      deleteTeamMember,
      inviteMembers,
      removeMember,
      timeZero,
      toggleMember
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/mixins';
@use 'src/shared/scss/base/var';

.team {
  &__tip {
    margin-top: 10px;
  }

  &-members {
    margin-bottom: 28px;
    p {
      @include mixins.font-12px-18lh-Bold-Upper;
      color: var.$dark-1;
    }
    &-list {
      &__item {
        list-style: none;
        margin-top: 12px;
        display: flex;
      }
    }
    &-invitation {
      &-list {
        &__item {
          position: relative;
          list-style: none;
          display: flex;
          align-items: flex-start;
        }

        &__item:hover &__icon {
          visibility: visible;
        }

        &__icon {
          position: absolute;
          right: -44px;
          cursor: pointer;
          font-size: 24px;
          padding: 19px 10px;
          opacity: 0.7;
          visibility: hidden;

          @media #{var.$small} {
            visibility: visible;
            position: relative;
            right: 0;
          }
        }
      }
    }
  }

  &-confirmation {
    &__text {
      @include mixins.font-18px-24lh-Regular;
      color: var.$dark-2;
      max-width: 360px;
      text-align: center;
    }
    &__actions {
      display: flex;
      align-items: center;
      justify-content: center;
      margin-top: 20px;
      & > * {
        margin: 0 10px;
      }
    }
  }

  &-container {
    max-width: 400px;
    margin: 0 auto;
  }

  &-invitations {
    text-align: center;

    &-form {
      margin-top: 28px;
    }
    &__field {
      margin-top: 6px;
      margin-bottom: 12px;
    }

    &__error {
      color: var.$red-1;
      @include mixins.font-12px-18lh-Medium;
      margin-bottom: 5px;
      text-align: center;
    }

    label {
      color: var.$dark-1;
      @include mixins.font-14px-20lh-Regular;
    }

    button {
      margin-top: 22px;
    }
  }
}
</style>
