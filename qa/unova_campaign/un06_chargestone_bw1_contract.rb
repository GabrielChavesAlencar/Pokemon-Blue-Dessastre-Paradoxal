# BW1 only; these are the later Chargestone exit battle rows, not Nimbasa.
module BlueUnovaChargestoneBW1
  ENTRY_ORDER=%i[triad_and_n_warning juniper_lucky_egg first_crystal].freeze
  FINISH_ORDER=%i[plasma_sublevel_clear n_exit_battle mistralton_departure].freeze
  GIFT=:LUCKYEGG
  PARTY=[
    [:BOLDORE,28,0,:STURDY,nil,%i[MUDSLAP IRONDEFENSE SMACKDOWN POWERGEM].freeze].freeze,
    [:FERROSEED,28,0,:IRONBARBS,nil,%i[METALCLAW PINMISSILE GYROBALL IRONDEFENSE].freeze].freeze,
    [:JOLTIK,28,0,:COMPOUNDEYES,nil,%i[ELECTROWEB BUGBITE GASTROACID SLASH].freeze].freeze,
    [:KLINK,28,2,:PLUS,nil,%i[THUNDERSHOCK GEARGRIND BIND CHARGEBEAM].freeze].freeze
  ].freeze

  def self.late_battle_ready?(local)
    required=ENTRY_ORDER+[:plasma_sublevel_clear]
    required.all? { |flag| local.include?(flag) } && !local.include?(:n_exit_battle)
  end
end
