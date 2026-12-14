# Champion Cup story order in the authorized Galar adaptation.
# A mounted adapter supplies certified role, scene and opponent receipts.
# No fake outcome, box edits, safe point, level-up or legend capture is performed here.
module BlueGalarWyndonFinale
  KEY=:@blue_galar_wyndon_finale_v1
  EDITION={sword: :bea,shield: :allister}.freeze
  MAP={wyndon:7010,stadium:7036,tower:7037,weald:7022,plant:7035}.freeze
  SCRIPT=[
    [:arrival,:wyndon,:native_arrival],
    [:semifinal_marnie,:stadium,:trainer_win],
    [:semifinal_hop,:stadium,:trainer_win],
    [:leon_absent,:wyndon,:scene],
    [:tower_key,:wyndon,:scene],
    [:tower_elevator,:tower,:multi_wins],
    [:oleana,:tower,:trainer_win],
    [:leon_reunited,:tower,:scene],
    [:finals_bede,:stadium,:trainer_win],
    [:finals_nessa,:stadium,:trainer_win],
    [:finals_variant,:stadium,:trainer_win],
    [:finals_raihan,:stadium,:trainer_win],
    [:broadcast,:stadium,:scene],
    [:weald_relics,:weald,:scene],
    [:chairman_rose,:plant,:trainer_win],
    [:eternatus_first,:plant,:native_first_battle],
    [:eternamax_capture,:plant,:native_capture],
    [:champion_leon,:stadium,:trainer_win],
    [:hall_of_fame,:stadium,:native_hall]
  ].map(&:freeze).freeze
  ROSE_KEY_INDEX=SCRIPT.index{|r|r.first==:tower_key}
  ROSE_ELEVATOR_INDEX=SCRIPT.index{|r|r.first==:tower_elevator}
  ROLES={
    semifinal_marnie: :wyndon_semifinal_marnie,semifinal_hop: :wyndon_semifinal_hop,
    oleana: :rose_tower_oleana,finals_bede: :wyndon_finals_bede,finals_nessa: :wyndon_finals_nessa,
    finals_raihan: :wyndon_finals_raihan,chairman_rose: :energy_plant_rose,champion_leon: :wyndon_champion_leon
  }.freeze

  def self.bind(owner:,edition:,galar_eight_badges:,verify:,rose_line:nil,tower_rooms:nil)
    return nil unless EDITION.key?(edition)&&[owner,galar_eight_badges,verify].all?{|cb|cb.is_a?(Proc)}
    return nil if rose_line && ![:key_valid_for_chapter?,:progress?,:elevator_can_start?].all?{|f|rose_line.respond_to?(f)}
    if tower_rooms
      return nil unless tower_rooms.is_a?(Hash)&&tower_rooms.keys.sort==[:elevator,:office]&&
        tower_rooms.values.all?{|m|m.is_a?(Integer)&&m.between?(7000,7999)&&!MAP.values.include?(m)}&&
        tower_rooms.values.uniq.size==2&&rose_line
      tower_rooms=tower_rooms.dup.freeze
    end
    Story.new(owner,edition,galar_eight_badges,verify,rose_line,tower_rooms)
  end

  class Story
    def initialize(owner,edition,badges,verify,rose_line,tower_rooms)
      @owner,@edition,@badge,@verify,@rose_line,@tower_rooms=owner,edition,badges,verify,rose_line,tower_rooms
    end

    def next_event
      own=identity
      row=own && read(own)
      row && SCRIPT[row[:cursor]]&.first
    end

    def observe(key,witness)
      own=identity
      row=own && read(own)
      want=row && SCRIPT[row[:cursor]]
      return false unless want && want[0]==key && witness.is_a?(Hash) &&
        witness.values_at(:owner,:starter)==own[2,2] &&
        $game_map && witness[:map]==$game_map.map_id && location_ok?(key,want[1],witness) &&
        witness[:kind]==want[2] && correct?(key,want[2],witness) &&
        @verify.call(key,witness,own)==true && identity==own && read(own)==row
      own[0].instance_variable_set(KEY,row.merge(cursor:row[:cursor]+1).freeze)
      true
    end

    def champion?
      own=identity
      row=own && read(own)
      row && row[:cursor]==SCRIPT.length
    end

    private
    def location_ok?(key,where,witness)
      case key
      when :tower_key
        @rose_line&.key_valid_for_chapter?(witness)==true
      when :tower_elevator
        witness[:map]==(@tower_rooms ? @tower_rooms.fetch(:elevator) : MAP.fetch(where))&&
          @rose_line&.elevator_can_start?(witness)==true
      when :oleana,:leon_reunited
        witness[:map]==(@tower_rooms ? @tower_rooms.fetch(:office) : MAP.fetch(where))
      else
        witness[:map]==MAP.fetch(where)
      end
    end

    def correct?(key,kind,report)
      return false if report[:skipped]==true
      case kind
      when :native_arrival
        report[:route10_or_certified_train]==true
      when :trainer_win
        role=key==:finals_variant ? :"wyndon_finals_#{EDITION.fetch(@edition)}" : ROLES.fetch(key)
        report[:role]==role && report[:result]==1 && report[:native_trainer_battle]==true
      when :multi_wins
        report[:hop_is_distinct_native_ally]==true && report[:real_elevator_wins]==3
      when :native_first_battle
        report[:species]==:ETERNATUS && report[:ordinary_form_repelled]==true
      when :native_capture
        report[:species]==:ETERNATUS && report[:eternamax_scene]==true &&
          report[:sword_and_shield_allies]==true && report[:stock_capture]==true
      when :native_hall
        report[:normal_champion_hall]==true && report[:actual_owner_party_review]==true
      else
        report[:signed_cutscene_completed]==true
      end
    end

    def identity
      id=@owner.call
      return nil unless id.is_a?(Array)&&id.length==4&&id[0]&&id[1] &&
        id[0].equal?($PokemonGlobal)&&id[1].equal?($player)&&$player.id==id[2]&&
        id[3].is_a?(Integer)&&@badge.call(id[0])==true
      id
    end

    def read(own)
      base={schema:1,owner:own[2],starter:own[3],edition:@edition,cursor:0}.freeze
      return base unless own[0].instance_variable_defined?(KEY)
      row=own[0].instance_variable_get(KEY)
      return nil unless row.is_a?(Hash)&&row.keys.sort==base.keys.sort &&
        row.values_at(:schema,:owner,:starter,:edition)==base.values_at(:schema,:owner,:starter,:edition) &&
        row[:cursor].is_a?(Integer)&&row[:cursor].between?(0,SCRIPT.length)
      return nil if row[:cursor]>ROSE_KEY_INDEX && @rose_line&.progress?(:key)!=true
      return nil if row[:cursor]>ROSE_ELEVATOR_INDEX && @rose_line&.progress?(:guard)!=true
      row
    end
  end
  private_constant :Story
end
