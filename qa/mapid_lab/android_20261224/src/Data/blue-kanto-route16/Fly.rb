# frozen_string_literal: true
# Independent Route 16 gift. Does not give a badge, teach a move or unlock
# Fly directly: native Kanto field policy still checks its own requirements.
module BlueKantoRoute16Fly
  ITEM = :HM02
  MOVE = :FLY
  CUT_ITEM = :HM01
  CUT = :CUT
  KEY = "kanto.route16.hm02.gift.v1".freeze

  def self.exact_hm?(item_db, id, move)
    return false unless item_db && item_db.exists?(id)
    item=item_db.get(id)
    item.id==id && item.move==move && item.is_HM? && item.consumable==false
  end

  # PokemonBag is 1-based; the Settings labels are zero-based.
  # Prefer the active TM/HM category to stale pocket IDs from another build.
  def self.fly_pocket(item_db)
    return nil unless defined?(Settings) && Settings.respond_to?(:bag_pocket_names)
    names=Settings.bag_pocket_names
    return nil unless names.is_a?(Array)
    z=Settings.respond_to?(:get_zcrystal_pocket) ? Settings.get_zcrystal_pocket : nil
    candidates=names.each_index.select { |i| names[i].to_s.split(/[^A-Za-z0-9]+/).any? { |part| %w[tm tms hm hms].include?(part.downcase) } }.map { |i| i+1 }.reject { |i| i==z }
    return candidates.first if candidates.size==1
    return nil unless candidates.empty?
    # Older POCO: its only attested field-tool category is Walkthrough.
    fields=[:BICYCLE,:DOWSINGMACHINE].map { |id| item_db.exists?(id) ? item_db.get(id).pocket : nil }
    p=fields.first
    return nil unless p.is_a?(Integer) && p>0 && p!=z && fields.uniq==[p] &&
      names[p-1].to_s.strip.downcase=="walkthrough"
    p
  end

  def self.install_fly_pocket!(item_db)
    return false unless exact_hm?(item_db,ITEM,MOVE)
    target=fly_pocket(item_db)
    return false unless target
    item=item_db.get(ITEM)
    item.instance_variable_set(:@pocket,target)
    item.pocket==target
  end

  def self.normalize_fly_bag!(bag,item_db)
    return false unless bag.respond_to?(:pockets) && install_fly_pocket!(item_db)
    target=item_db.get(ITEM).pocket
    pockets=bag.pockets
    return false unless pockets.is_a?(Array) && pockets[target].is_a?(Array)
    stale=pockets.each_index.select { |i| i!=target && pockets[i].is_a?(Array) &&
      pockets[i].any? { |row| row.is_a?(Array) && row[0]==ITEM } }
    return true if stale.empty?
    return false unless stale.all? { |i| pockets[i].select { |r| r.is_a?(Array) && r[0]==ITEM }.all? { |r| r.size==2 && r[1].is_a?(Integer) && r[1]>0 } }
    at_target=lambda { |p| p[target].any? { |r| r.is_a?(Array) && r[0]==ITEM && r[1].is_a?(Integer) && r[1]>0 } }
    unless at_target.call(pockets)
      return false unless bag.can_add?(ITEM,1) && bag.add(ITEM,1)
      pockets=bag.pockets
      return false unless at_target.call(pockets)
    end
    stale.each { |i| pockets[i].reject! { |row| row.is_a?(Array) && row[0]==ITEM } if pockets[i].is_a?(Array) }
    true
  end

  def self.exact_owner?(map,event,player,expected)
    return false unless expected.is_a?(Array) && expected.size==5
    map_id, id, name, xy, stance = expected
    return false unless map && map.map_id==map_id && event && map.events[id].equal?(event) &&
                        event.name==name && [event.x,event.y]==xy && player
    at=[player.x,player.y]
    return false unless xy.zip(at).sum { |a,b| (a-b).abs }==1
    stance.nil? || stance==at
  end

  def self.cut_ready?(map:,event:,player:,expected:,state:,bag:,item_db:,badges:,field:)
    exact_owner?(map,event,player,expected) && state.is_a?(Hash) && state["current"]=="KANTO" &&
      badges.include?("CASCADE") && exact_hm?(item_db,CUT_ITEM,CUT) && bag && bag.has?(CUT_ITEM) &&
      field.call(CUT)==:allowed
  end

  def self.cut_allowed?(event_id,event,expected)
    return false unless defined?(BlueRegionalPolicy) && defined?(BlueRegions) &&
                        expected && expected[1]==event_id
    state=BlueRegionalPolicy.state
    return false unless state.is_a?(Hash) && state["current"]=="KANTO"
    return false unless exact_owner?($game_map,event,$game_player,expected)
    allowed=cut_ready?(map:$game_map,event:event,player:$game_player,expected:expected,state:state,
                       bag:$bag,item_db:GameData::Item,badges:BlueRegions.local_achievements(state,"KANTO"),
                       field:BlueRegionalPolicy.method(:field_result))
    pbMessage("Para cortar esta árvore, você precisa da Insígnia Cascade de Kanto, do HM01 e de um Pokémon compatível.") unless allowed
    allowed
  end

  def self.receive(map:, event:, player:, expected:, progress:, bag:, item_db:)
    return :closed unless exact_owner?(map,event,player,expected) && progress.is_a?(Hash)
    return :unavailable unless bag && exact_hm?(item_db,ITEM,MOVE)
    return :pocket_unverified unless fly_pocket(item_db)
    return :bag_full unless normalize_fly_bag!(bag,item_db)
    return :already_received if progress[KEY]==true
    return :already_owned if bag.has?(ITEM)
    return :bag_full unless bag.can_add?(ITEM,1)
    return :bag_full unless bag.add(ITEM,1)
    return :bag_full unless bag.has?(ITEM)
    progress[KEY]=true
    :received
  end

  # expected must come from the signed map staging output, not a common config.
  def self.on_interact(event_id, event, expected)
    return :closed unless defined?(BlueKantoPilot) && BlueKantoPilot.kanto_current? &&
                          expected && expected[1]==event_id && defined?(BlueRegionalPolicy) &&
                          BlueRegionalPolicy.state&.fetch("current",nil)=="KANTO"
    result=receive(map:$game_map,event:event,player:$game_player,expected:expected,
                   progress:BlueKantoPilot.progress,bag:$bag,item_db:GameData::Item)
    case result
    when :received
      pbMessage("Você recebeu o HM02, Fly!")
    when :already_received,:already_owned
      pbMessage("Espero que Fly ajude na sua viagem!")
    when :pocket_unverified
      pbMessage("A categoria de HMs nesta versao nao foi confirmada. Nenhum item foi alterado.")
    when :bag_full
      pbMessage("Não há espaço na Bolsa. Volte quando puder guardar o HM02.")
    end
    result
  end
end

