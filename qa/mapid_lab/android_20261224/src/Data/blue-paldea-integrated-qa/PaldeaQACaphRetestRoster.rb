# Retest fixture only: two temporary opponents' test partners, never saved.
module PaldeaQACaphRetestRoster
  module Change
    def make(spec)
      if spec[0]==:GARDEVOIR && spec[1]==61 &&
          PaldeaQACaphTemporaryCoverage::DONORS.any?{|row|row.equal?(spec)}
        skill=[:MOONBLAST,:DAZZLINGGLEAM,:PSYCHIC,:MYSTICALFIRE].freeze
        p=super([:GARDEVOIR,65,:SYNCHRONIZE,skill,:MODEST].freeze)
        return nil unless p && p.moves.map(&:id)==skill
        p.moves.each{|m| m.ppup=3; m.pp=m.total_pp}
        return nil unless p.moves.all?{|m|m.ppup==3 && m.pp==m.total_pp}
        Paldea02.note("CAPH_QA_RETEST_PP #{p.moves.map(&:pp).inspect}")
        return p
      end
      super
    end
  end
  def self.bind!
    return false unless BlueKalosAndroidBoot.owned?
    PaldeaQACaphTemporaryCoverage.singleton_class.prepend(Change)
    Paldea02.note("CAPH_QA_RETEST_ROSTER_BOUND")
    true
  end
end
PaldeaQACaphRetestRoster.bind!
