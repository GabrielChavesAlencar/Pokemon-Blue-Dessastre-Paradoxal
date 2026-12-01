# Detached decision model for a future R17 mount. Never load this in Game.exe.
# Valid input vocabulary is not a witness that any native input or asset exists.
module QaKalosR17MountContract
  UNMOUNTED_ANCHOR = [29, 17].freeze
  ANCHOR_REGION = :KALOS
  ANCHOR_SYMBOL = :R17_TRILHA_BAIXA
  DIRECTIONS = {2 => [0, 1].freeze, 4 => [-1, 0].freeze,
                6 => [1, 0].freeze, 8 => [0, -1].freeze}.freeze
  WITNESSES = %i[map_binding rider_graphics snow_terrain rock_events movement_adapter].freeze
  HEX_HASH = /\A[0-9a-f]{64}\z/

  # All results remain QA-only. A positive result predicts a safe decision
  # given scoped evidence; it cannot grant movement, a MapID, or a save flag.
  Decision = Struct.new(:result, :reason, :session, keyword_init: true)
  Session = Struct.new(:actor_identity, :map_identity, :binding_identity, :witness_hashes, keyword_init: true)

  def self.no(reason)
    Decision.new(result: :blocked, reason: reason).freeze
  end

  def self.review(reason, session = nil)
    Decision.new(result: :detached_candidate_only, reason: reason, session: session).freeze
  end

  def self.coordinate?(point)
    point.is_a?(Array) && point.length == 2 &&
      point.all? { |v| v.is_a?(Integer) && v.between?(0, 2047) }
  end

  def self.witness_vocabulary?(witnesses)
    witnesses.is_a?(Hash) && witnesses.length == WITNESSES.length &&
      WITNESSES.all? { |key|
        value = witnesses[key]
        value.is_a?(String) && value.match?(HEX_HASH)
      }
  end

  def self.safe_action_frame?(frame)
    frame.is_a?(Hash) && frame[:region] == ANCHOR_REGION && frame[:symbol] == ANCHOR_SYMBOL &&
      frame[:actor_identity] && frame[:map_identity] && frame[:binding_identity] &&
      frame[:frost_cavern_rescued] == true && frame[:idle] == true &&
      frame[:stock_vehicle] == :none &&
      coordinate?(frame[:position]) && DIRECTIONS.key?(frame[:direction])
  end

  def self.match_session?(frame, session, witnesses)
    session.instance_of?(Session) && session.frozen? && safe_action_frame?(frame) &&
      session.actor_identity.equal?(frame[:actor_identity]) &&
      session.map_identity.equal?(frame[:map_identity]) &&
      session.binding_identity.equal?(frame[:binding_identity]) &&
      session.witness_hashes == witnesses
  end

  def self.point_in_front(frame)
    x, y = frame[:position]
    dx, dy = DIRECTIONS.fetch(frame[:direction])
    [x + dx, y + dy]
  end

  def self.request_mount(frame, witnesses: nil)
    return no(:missing_detached_witnesses) unless witness_vocabulary?(witnesses)
    return no(:wrong_region_state_or_vehicle) unless safe_action_frame?(frame)
    unless frame[:position] == UNMOUNTED_ANCHOR && frame[:surface] == :verified_dry_anchor
      return no(:not_at_authored_dry_anchor)
    end
    session = Session.new(actor_identity: frame[:actor_identity], map_identity: frame[:map_identity],
                          binding_identity: frame[:binding_identity],
                          witness_hashes: witnesses.transform_values { |x| x.dup.freeze }.freeze).freeze
    review(:could_mount_at_anchor, session)
  end

  def self.request_snow_step(frame, session, witnesses: nil, target: nil)
    return no(:missing_detached_witnesses) unless witness_vocabulary?(witnesses)
    return no(:missing_current_session) unless match_session?(frame, session, witnesses)
    return no(:unexpected_target_tile) unless target.is_a?(Hash) &&
      coordinate?(target[:position]) && target[:position] == point_in_front(frame) &&
      target[:map_identity].equal?(frame[:map_identity]) &&
      target[:binding_identity].equal?(frame[:binding_identity]) &&
      target[:surface] == :verified_mount_snow && target[:obstruction] == :none
    review(:could_step_on_reviewed_snow, session)
  end

  def self.request_rock_action(frame, session, witnesses: nil, rock: nil)
    return no(:missing_detached_witnesses) unless witness_vocabulary?(witnesses)
    return no(:missing_current_session) unless match_session?(frame, session, witnesses)
    return no(:unbound_or_used_rock) unless rock.is_a?(Hash) &&
      coordinate?(rock[:position]) && rock[:position] == point_in_front(frame) &&
      rock[:map_identity].equal?(frame[:map_identity]) &&
      rock[:binding_identity].equal?(frame[:binding_identity]) &&
      rock[:kind] == :reviewed_r17_breakable_rock && rock[:already_broken] == false
    review(:could_trigger_bound_rock, session)
  end

  def self.request_dismount(frame, session, witnesses: nil)
    return no(:missing_detached_witnesses) unless witness_vocabulary?(witnesses)
    return no(:missing_current_session) unless match_session?(frame, session, witnesses)
    unless frame[:position] == UNMOUNTED_ANCHOR && frame[:surface] == :verified_dry_anchor
      return no(:no_reviewed_dry_exit_here)
    end
    review(:could_dismount_at_anchor)
  end
end
