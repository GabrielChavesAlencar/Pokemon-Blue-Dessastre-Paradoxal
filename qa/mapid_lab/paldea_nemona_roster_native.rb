# Read-only restored GameData verifier. No map activation, battle, trainer or Pokemon creation.
module PaldeaNemonaRosterNative
  MARKER="MAPID_PALDEA_A04M_NEMONA_NATIVE_RESTORED_ROSTERS_OK"
  ALLOWED=[:QUAXLY,:SPRIGATITO,:FUECOCO,:PAWMI].freeze
  STARTERS=["SPRIGATITO","FUECOCO","QUAXLY"].freeze
  TRAINER="PALDEAN_SV_NEMONA"

  def self.need(ok,why)
    raise why unless ok
  end

  def self.safe
    need($game_temp.nil? || (!$game_temp.in_battle && !$game_temp.player_transferring),
         "unexpected battle or transfer while reading GameData")
  end

  def self.run
    nonce=ENV.fetch("BLUE_PALDEA_A04M_NEMONA_ROSTER_NONCE")
    profile=File.realpath(ENV.fetch("BLUE_PALDEA_A04M_NEMONA_ROSTER_PROFILE"))
    saves=File.realpath(File.join(profile,"saves"))
    need(nonce.match?(/\A[0-9a-f]{24}\z/) && File.dirname(saves).casecmp?(profile) &&
         Dir.empty?(saves),"not a disposable Win profile")
    safe
    index=load_data("Data/MapInfos.rxdata")
    need([8000,8001,8002,8012,8013,8014,8028,8029,8031].none? { |id| index.key?(id) },
         "unexpected Paldea inventory")
    GameData.load_all
    type,expected_species,teams=load_data("Data/blue-paldea-nemona-roster-native-route.dat")
    need(type==TRAINER && expected_species.map { |r| r[0].to_sym }==ALLOWED &&
         teams.map(&:first)==STARTERS && teams.all? { |r| r[1].length==2 },
         "wrong restored roster preflight")
    lines=[]
    abilities={}
    expected_species.each do |label,normal,hidden|
      ident=label.to_sym
      obj=GameData::Species.get(ident)
      actual_normal=obj.abilities.map(&:to_s)
      actual_hidden=obj.hidden_abilities.map(&:to_s)
      need(obj.id==ident && obj.form==0 &&
           actual_normal==normal && actual_hidden==hidden,
           "#{label} species still has modified abilities or unexpected origin: #{[actual_normal,actual_hidden].inspect}")
      (normal+hidden).uniq.each do |sym|
        need(GameData::Ability.get(sym.to_sym).id==sym.to_sym,"missing compiled ability #{sym}")
      end
      abilities[label]=actual_normal
      lines << ["species",label,actual_normal.join(","),actual_hidden.join(",")].join("|")
    end
    teams.each do |starter,mons|
      mons.each do |label,level,want,moves,tera|
        need(abilities.key?(label) && abilities.fetch(label).count(want)==1 &&
             moves.length.between?(1,4) && moves.uniq.length==moves.length &&
             ((label=="PAWMI" && level==9 && tera=="ELECTRIC") ||
              (label!="PAWMI" && level==8 && tera.nil?)),
             "unknown native roster member or level/Tera")
        moves.each do |move|
          data=GameData::Move.get(move.to_sym)
          need(data.id==move.to_sym && data.total_pp>0,"missing or unusable compiled move #{move}")
        end
        need(tera.nil? || GameData::Type.get(tera.to_sym).id==tera.to_sym,"missing native Tera type")
        lines << ["party",starter,label,level,want,abilities.fetch(label).index(want),moves.join(","),tera || "-"].join("|")
      end
    end
    need(GameData::TrainerType.get(type.to_sym).id==type.to_sym,"the exact portrait trainer type is not compiled")
    lines << "type|#{type}"
    safe
    need(Dir.empty?(saves),"roster read wrote a save")
    File.binwrite(File.join(profile,"roster.txt"),[nonce,MARKER,*lines].join("\n")+"\n")
    puts MARKER
  end
end
