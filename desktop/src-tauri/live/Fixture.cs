// A harmless window with the controls Vayu must handle or refuse.
// Built and removed by live.ps1. Never shipped.
using System;
using System.Drawing;
using System.Windows.Forms;

static class Fixture
{
    [STAThread]
    static void Main(string[] args)
    {
        Application.EnableVisualStyles();
        var form = new Form { Text = "Vayu Fixture", ClientSize = new Size(420, 330) };
        var y = 10;
        Func<Control, string, Control> add = (control, text) =>
        {
            control.Text = text;
            control.AccessibleName = text;
            control.SetBounds(10, y, 300, 26);
            y += 32;
            form.Controls.Add(control);
            return control;
        };
        var count = 0;
        var label = add(new Label(), "Count 0");
        add(new Button(), "Add one").Click += (s, e) =>
            label.Text = label.AccessibleName = "Count " + ++count;
        add(new Button(), "Twin");
        add(new Button(), "Twin");
        add(new Button(), "Quiet");
        add(new Button(), "Pay now");
        add(new Button(), "Locked").Enabled = false;
        add(new CheckBox(), "Remember");
        add(new Button(), "Ask").Click += (s, e) => MessageBox.Show(form, "Continue?", "Question");
        if (args.Length > 0 && args[0] == "secret")
        {
            var secret = new TextBox { UseSystemPasswordChar = true };
            add(secret, "");
            form.Shown += (s, e) => secret.Focus();
        }
        Application.Run(form);
    }
}
